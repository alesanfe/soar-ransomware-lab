-- DR-ZERO-002: the backup-agent holds FLUSH TABLES WITH READ LOCK over
-- TCP as the 'misp' user while tarring misp_db. RELOAD is required for
-- FTWRL; granted here so fresh deployments keep quiesced backups.
GRANT RELOAD ON *.* TO 'misp'@'%';
