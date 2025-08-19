# AWS Athena Installation and Usage Guide

This guide explains how to use AWS Athena in jupyterlab-sql-explorer.

## Installation

### 1. Basic Installation

```bash
pip install jupyterlab-sql-explorer[athena]
```

### 2. Manual Installation (Optional)

If the above command does not work:

```bash
pip install jupyterlab-sql-explorer
pip install pyathena>=2.0.0
```

## AWS Configuration

### 1. AWS Credentials

To connect to AWS Athena, you need the following information:

- **Access Key ID**: AWS IAM user's access key
- **Secret Access Key**: AWS IAM user's secret key
- **Region**: AWS region where Athena is located (e.g., ap-south-1, us-east-1)
- **Workgroup**: Athena workgroup (default: primary)
- **S3 Staging Directory**: The S3 bucket path where query results will be stored

### 2. IAM Permissions

Users connecting to Athena require the following permissions:

```json
{
    “Version”: “2012-10-17”,
    “Statement”: [
        {
            “Effect”: “Allow”,
            “Action”: [
                “athena:StartQueryExecution”,
                “athena:GetQueryExecution”,
                “athena:GetQueryResults”,
                “athena:StopQueryExecution”,
                “athena:GetWorkGroup”,
                “athena:ListWorkGroups”,
                “athena:ListDataCatalogs”,
                “athena:GetDataCatalog”,
                “athena:ListDatabases”,
                “athena:GetDatabase”,
                “athena:ListTableMetadata”,
                “athena:GetTableMetadata”
            ],
            “Resource”: “*”
        },
        {
            “Effect”: “Allow”,
            “Action”: [
                “s3:GetBucketLocation”,
                “s3:GetObject”,
                “s3:ListBucket”,
                “s3:PutObject”
            ],
            “Resource”: [
                “arn:aws:s3:::your-staging-bucket”,
                “arn:aws:s3:::your-staging-bucket/*”
            ]
        }
    ]
}
```

## Usage

### 1. Create a new connection

1. Open the SQL Explorer panel in JupyterLab
2. Click the “Add new database connection” button
3. Select “AWS Athena” as the database type
4. Enter the following information:
   - **Name**: Display name of the connection
   - **ID**: Unique ID of the connection
   - **Access Key**: AWS access key ID
   - **Secret Key**: AWS secret access key
   - **Region**: AWS region (e.g., ap-south-1)
   - **Workgroup**: Athena workgroup (default: primary)
   - **S3 Staging Dir**: S3 bucket path (e.g., s3://my-bucket/athena-results/)

### 2. Test the connection

Once the connection has been successfully created:
1. Click the newly created Athena connection in the connection list
2. The database and table list will be displayed
3. Click on a table to view column information

### 3. Run SQL Query

1. Right-click on the connection and select “Open Sql Console”
2. Write and execute an SQL query
3. The results will be displayed in table form

## Example

### Basic Query Example

```sql
-- View table list
SHOW TABLES;

-- View data from a specific table
SELECT * FROM your_database.your_table LIMIT 10;

-- Aggregate query
SELECT 
    column1,
    COUNT(*) as count
FROM your_database.your_table
GROUP BY column1
ORDER BY count DESC;
```

## Troubleshooting

### 1. Connection Error

- Verify that your AWS credentials are correct
- Verify that the region is correct
- Verify that the S3 staging directory exists and is accessible

### 2. Permission Error

- Verify that the IAM user has the necessary permissions
- Verify that you have access permissions for the Athena workgroup

### 3. pyathena installation error

```bash
# Upgrade pip
pip install --upgrade pip

# Reinstall pyathena
pip uninstall pyathena
pip install pyathena>=2.0.0
```

## Advanced settings

### 1. Using environment variables

You can set AWS credentials as environment variables:

```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=ap-south-1
```

### 2. AWS CLI settings

You can set credentials using the AWS CLI:

```bash
aws configure
```

Once configured, pyathena will automatically use the AWS CLI settings.

## Support

If you encounter any issues, please check the following:

1. Whether the pyathena library is installed correctly
2. Whether your AWS credentials are valid
3. Whether your network connection is working properly
4. Check the JupyterLab logs for error messages