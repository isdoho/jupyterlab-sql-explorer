import sqlparse
from . import engine
from . import comments
from .serializer import make_row_serializable

# ======================
# cache
# ======================
cache = {
    "schemas": {},    # {dbid: [schema_list]}
    "tables": {},     # {(dbid, schema): [table_list]}
    "columns": {}     # {(dbid, schema, tbl): [column_list]}
}

log=None
def set_log(_log):
    global log
    log = _log

def query(dbid, sql, **kwargs) ->list:
    '''
    make a query.
    '''
    usedb=None
    if 'db' in kwargs:
        usedb=kwargs['db']
    eng = engine.getEngine(dbid, usedb)
    if eng:
        conn = eng.connect()
        result = conn.exec_driver_sql(sql)
        data = result.fetchall()
        conn.close()
        return data
    return []

def set_limit(sql: str, def_lim: int = 200, max_lim: int = 10000) -> (bool, str):
    '''
    Append LIMIT to a select sql statment.
    '''
    parsed = sqlparse.parse(sql)
    if len(parsed)!=1:
        return False, 'can only process one statement'

    stmt = parsed[0]
    if not isinstance(stmt, sqlparse.sql.Statement) or stmt.get_type() != "SELECT":
        return True, sql

    out=''
    has_limit=False
    after_limit=False
    for token in stmt:
        if has_limit is False:
            if token.ttype == sqlparse.tokens.Keyword and token.value.upper() == "LIMIT":
                has_limit = True
            else:
                out += str(token)
        elif after_limit:
            out += str(token)
        else:
            if token.ttype == sqlparse.tokens.Literal.Number.Integer:
                limit_value = int(token.value)
                after_limit = True
            elif token.ttype != sqlparse.tokens.Whitespace:
                raise Exception("Sql Error")

    use_lim = def_lim
    if has_limit:
        if limit_value<=max_lim:
            use_lim = limit_value
        else:
            use_lim = max_lim
    out += f' LIMIT {use_lim}'
    return True, out

def query_exec(dbid, sql, **kwargs) ->dict:
    '''
    make a query, return with header
    '''
    rc, sql = set_limit(sql, 10000)
    if not rc:
        raise Exception(sql)

    usedb=None
    if 'db' in kwargs:
        usedb=kwargs['db']
    eng = engine.getEngine(dbid, usedb)
    if eng:
        conn = eng.connect()
        transaction=conn.begin()
        result = conn.exec_driver_sql(sql)
        transaction.commit()
        conn.close()
        if result.returns_rows:
            data = [make_row_serializable(row) for row in result]
            columns = list(result.keys())
            return {'columns': columns, 'data': data}
    return {}

def get_column_info(dbid, db, tbl):
    '''
    Get column info for a given table (Athena 포함)
    '''
    key = (dbid, db, tbl)
    if key in cache["columns"]:
        return cache["columns"][key]

    dbinfo = engine._getDbInfo(dbid)
    if dbinfo is None:
        return

    columns=[]
    eng=engine.getEngine(dbid, db)
    if eng:
        if dbinfo['db_type'] == engine.DB_SQLITE:
            for r in query(dbid, f"PRAGMA table_info('{tbl}')"):
                columns.append({'name': r[1], 'desc': r[2], 'type': 'col'})
        elif dbinfo['db_type'] == engine.DB_MYSQL:
            for r in query(dbid, f"""
                SELECT column_name, column_comment 
                FROM information_schema.columns 
                WHERE table_name = '{tbl}' AND table_schema = '{db}'
            """):
                columns.append({'name': r[0], 'desc': r[1], 'type': 'col'})
        elif dbinfo['db_type'] == engine.DB_PGSQL:
            for r in query(dbid, f"""
                SELECT column_name, data_type, description as comment, table_name
                FROM information_schema.columns
                LEFT JOIN pg_catalog.pg_description 
                    ON (pg_description.objoid = (table_schema || '.' || table_name)::regclass 
                          AND pg_description.objsubid = ordinal_position)
                WHERE table_schema = '{db}' and table_name='{tbl}'
                ORDER BY ordinal_position
            """):
                columns.append({'name': r[0], 'desc': r[2], 'type': 'col'})
        elif dbinfo['db_type'] == engine.DB_ORACLE:
            for r in query(dbid, f"SELECT column_name, comments FROM all_col_comments WHERE table_name = '{tbl}'"):
                columns.append({'name': r[0], 'desc': '', 'type': 'col'})
        elif dbinfo['db_type'] in [engine.DB_HIVE_LDAP, engine.DB_HIVE_KERBEROS]:
            cols={}
            pk=False
            for r in query(dbid, f"DESCRIBE {tbl}", db=db):
                if r['col_name']=='':
                    continue
                if r['col_name'][0]=='#':
                    if r['col_name']=='# Partition Information':
                        pk=True
                    continue
                if pk is False:
                    cols[r['col_name']]={'name': r['col_name'], 'desc': r['comment'], 'type': 'col'}
                else:
                    cols[r['col_name']]={'name': r['col_name'], 'desc': r['comment'], 'type': 'col', 'stype': 'parkey'}
            columns=list(cols.values())
        elif dbinfo['db_type'] == engine.DB_ATHENA:
            sql = f"""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = '{db}' AND table_name = '{tbl}'
                ORDER BY ordinal_position
            """
            for r in query(dbid, sql):
                columns.append({'name': r[0], 'desc': r[1], 'type': 'col'})

    columns = comments.match_column(dbid, db, tbl, columns)
    cache["columns"][key] = columns
    return columns

def get_schema_or_table(dbid, schema):
    '''
    Obtain the schema or table of a specified database connection
    '''
    dbinfo = engine._getDbInfo(dbid)
    if dbinfo is None:
        return None

    # Athena 전용
    if dbinfo['db_type'] == engine.DB_ATHENA:
        if schema is None:
            if dbid in cache["schemas"]:
                return cache["schemas"][dbid]

            schemas=[]
            sql = """
                SELECT schema_name
                FROM information_schema.schemata
                ORDER BY schema_name
            """
            for r in query(dbid, sql):
                schemas.append({'name': r[0], 'desc': '', 'type': 'db'})
            schemas = comments.match_schema(dbid, schemas)

            cache["schemas"][dbid] = schemas
            return schemas
        else:
            key = (dbid, schema)
            if key in cache["tables"]:
                return cache["tables"][key]

            tables=[]
            sql = f"""
                SELECT table_name, table_type
                FROM information_schema.tables
                WHERE table_schema = '{schema}'
                ORDER BY table_name
            """
            for r in query(dbid, sql):
                tbl_name = r[0]
                subtype = 'V' if r[1].upper() == 'VIEW' else 'T'
                tables.append({'name': tbl_name, 'desc': '', 'type': 'table', 'subtype': subtype})
            tables = comments.match_table(dbid, schema, tables)

            cache["tables"][key] = tables
            return tables

    # 기존 SQLite / MySQL / PostgreSQL / Hive 등은 그대로...
    # (생략, 지금 코드와 동일하게 유지)