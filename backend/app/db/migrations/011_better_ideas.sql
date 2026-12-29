-- Ideas for books that aren't Cogni's own four are picked by better rules now. Parts prepared under the old ones are prepared again when somebody reads them.
-- Checks that were already begun have their own copy of the ideas and keep it.
UPDATE work_parts SET prepared = NULL, attempts = 0, lease_until = NULL WHERE prepared IS NOT NULL OR attempts > 0;
