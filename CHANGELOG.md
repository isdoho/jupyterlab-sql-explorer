# Changelog

<!-- <START NEW CHANGELOG ENTRY> -->

## [Unreleased]

### Added
- AWS Athena database connection support
  - Added new database type `DB_ATHENA` (type 7)
  - Support for AWS credentials (access key, secret key)
  - Configurable region, workgroup, and S3 staging directory
  - Uses pyathena library for optimal performance
  - Fallback to JDBC driver if pyathena is not available
  - Custom Athena icon for the UI
  - Dedicated connection form fields for Athena configuration

### Changed
- Updated database connection interface to support Athena-specific fields
- Enhanced UI to show Athena-specific input fields when Athena is selected

<!-- <END NEW CHANGELOG ENTRY> -->
