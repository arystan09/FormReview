from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("extraction", "0005_extractionjob_remove_extractionrun_extraction_mode_and_more"),
        ("documents", "0003_job_heartbeat_at"),
    ]
    operations = [
        migrations.RunSQL("""
      CREATE FUNCTION formreview_job_guard() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN
        IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Job history is retained'; END IF;
        IF TG_TABLE_NAME = 'documents_job' THEN
          IF NEW.document_id <> OLD.document_id THEN
            RAISE EXCEPTION 'Parse input is immutable'; END IF;
        ELSE
          IF NEW.text_version_id <> OLD.text_version_id OR NEW.config_id <> OLD.config_id
            OR NEW.mode <> OLD.mode OR NEW.request_hash <> OLD.request_hash THEN
            RAISE EXCEPTION 'Extraction input is immutable'; END IF;
          IF NEW.run_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM extraction_extractionrun r WHERE r.id = NEW.run_id
            AND r.text_version_id = NEW.text_version_id AND r.config_id = NEW.config_id
            AND r.request_hash = NEW.request_hash AND r.mode = NEW.mode) THEN
            RAISE EXCEPTION 'Extraction publication binding mismatch'; END IF;
        END IF;
        IF OLD.status IN ('succeeded', 'failed') THEN
          RAISE EXCEPTION 'Finished jobs are immutable'; END IF;
        IF NEW.attempts < OLD.attempts OR NEW.attempts > GREATEST(OLD.attempts, 2)
          OR NEW.attempts > OLD.attempts + 1 THEN
          RAISE EXCEPTION 'Invalid job generation'; END IF;
        RETURN NEW;
      END; $$;
      CREATE TRIGGER parse_job_guard BEFORE UPDATE OR DELETE ON documents_job
        FOR EACH ROW EXECUTE FUNCTION formreview_job_guard();
      CREATE TRIGGER extraction_job_guard BEFORE UPDATE OR DELETE ON extraction_extractionjob
        FOR EACH ROW EXECUTE FUNCTION formreview_job_guard();
    """)
    ]
