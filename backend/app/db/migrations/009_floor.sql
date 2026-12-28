-- The minimum a day was read under. Raising it later must not take away a streak that was earned. Today's rows follow the setting (reading.set_floor).
ALTER TABLE reading_sessions ADD COLUMN floor_pages INTEGER CHECK (floor_pages > 0);
UPDATE reading_sessions s SET floor_pages = u.floor_pages FROM users u WHERE u.id = s.user_id;
