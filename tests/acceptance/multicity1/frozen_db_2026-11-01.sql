CREATE TABLE brokers (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    display_name   TEXT,
    name           TEXT,
    pronoun        TEXT,
    phone          TEXT,
    zalo           TEXT,
    facebook       TEXT,
    status         TEXT NOT NULL DEFAULT 'new',
    listings_count INTEGER NOT NULL DEFAULT 0,
    approved_count INTEGER NOT NULL DEFAULT 0,
    match_requests_sent     INTEGER NOT NULL DEFAULT 0,
    match_responses_received INTEGER NOT NULL DEFAULT 0,
    match_contacts_unlocked INTEGER NOT NULL DEFAULT 0,
    last_match_at  REAL,
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
, tier TEXT NOT NULL DEFAULT 'free', tier_expires_at REAL, listing_limit INTEGER NOT NULL DEFAULT 20, seen_hints TEXT NOT NULL DEFAULT '[]', notify_match INTEGER NOT NULL DEFAULT 1, notify_quality INTEGER NOT NULL DEFAULT 1, notify_trial INTEGER NOT NULL DEFAULT 1, notify_booking INTEGER NOT NULL DEFAULT 1, false_refresh_reports INTEGER NOT NULL DEFAULT 0, refresh_cooldown_until REAL, notify_viewing INTEGER NOT NULL DEFAULT 1, notify_digest INTEGER NOT NULL DEFAULT 1, notify_followup INTEGER NOT NULL DEFAULT 1, last_seen_at REAL, post_settings TEXT NOT NULL DEFAULT '{}', trial_ends_at REAL);
INSERT INTO "brokers" VALUES(1001,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'new',3,3,0,0,0,NULL,1.79238132502832048231e+09,1.79238132502832048231e+09,'free',NULL,20,'[]',1,1,1,1,0,NULL,1,1,1,NULL,'{}',NULL);
INSERT INTO "brokers" VALUES(1002,NULL,'x',NULL,'x','x','x',NULL,'new',14,14,0,0,0,NULL,1.79216319027142478859e+09,1.79334253681628208454e+09,'free',NULL,20,'[]',1,1,1,1,0,NULL,1,1,1,1793451975.23756,'{}',NULL);
INSERT INTO "brokers" VALUES(1003,NULL,'x',NULL,'x',NULL,NULL,NULL,'new',0,0,0,0,0,NULL,1.79216317951870944824e+09,1.79216356923183051108e+09,'free',NULL,20,'[]',1,1,1,1,0,NULL,1,1,1,NULL,'{}',NULL);
CREATE TABLE clients (
    id              TEXT PRIMARY KEY,
    broker_id       INTEGER NOT NULL REFERENCES brokers(user_id),
    name            TEXT,
    phone           TEXT,
    budget_min      REAL,
    budget_max      REAL,
    bedrooms        REAL,
    district        TEXT,
    property_type   TEXT,
    requirements_raw TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'new',
    urgency         TEXT NOT NULL DEFAULT 'normal',
    notes           TEXT NOT NULL DEFAULT '',
    viewed_listings TEXT NOT NULL DEFAULT '[]',
    sent_listings   TEXT NOT NULL DEFAULT '[]',
    client_choice   TEXT NOT NULL DEFAULT '',
    created_at      REAL NOT NULL,
    updated_at      REAL NOT NULL,
    last_contact_at REAL
, move_in_date TEXT, pets TEXT, lease_months INTEGER, ward TEXT, accepted_bedrooms TEXT NOT NULL DEFAULT '[]', accepted_areas TEXT NOT NULL DEFAULT '[]', excluded_areas TEXT NOT NULL DEFAULT '[]', budget_approx INTEGER NOT NULL DEFAULT 0, noshow_at REAL, gender TEXT, language TEXT);
INSERT INTO "clients" VALUES('cli:31a2d608ff6a',1002,'x','x',10000000.0,15000000.0,2.0,NULL,'x','','sent','normal','','[]','[]','',1.7928141642795223376e+09,1.79342040161267206599e+09,1.79342040161267206599e+09,'x','x',12,NULL,'[]','[]','[]',0,NULL,NULL,'vi');
CREATE TABLE deal_audit (
            id TEXT PRIMARY KEY,
            deal_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            field TEXT NOT NULL,
            old_value TEXT NOT NULL DEFAULT '',
            new_value TEXT NOT NULL DEFAULT '',
            fee_old INTEGER,
            fee_new INTEGER,
            fee_rate REAL NOT NULL,
            actor_id INTEGER NOT NULL,
            source TEXT NOT NULL,
            snapshot TEXT NOT NULL DEFAULT '{}',
            at REAL NOT NULL
        );
CREATE TABLE deals (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id      TEXT,
    client_name    TEXT NOT NULL DEFAULT '',
    listing_id     TEXT,
    commission_vnd REAL,
    paid           INTEGER NOT NULL DEFAULT 0,
    closed_at      REAL NOT NULL,
    notes          TEXT NOT NULL DEFAULT '',
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
, received_at REAL, bill_sent_at REAL);
CREATE TABLE listing_refresh_log (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id     TEXT NOT NULL,
            broker_id      INTEGER NOT NULL,
            claimed_status TEXT NOT NULL,
            velocity_flag  INTEGER NOT NULL DEFAULT 0,
            created_at     REAL NOT NULL
        );
CREATE TABLE listing_reports (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            token      TEXT NOT NULL,
            listing_id TEXT NOT NULL,
            broker_id  INTEGER NOT NULL,
            reason     TEXT NOT NULL,
            created_at REAL NOT NULL,
            reviewed   INTEGER NOT NULL DEFAULT 0
        );
CREATE TABLE match_notifications (
            request_id TEXT NOT NULL,
            broker_id  INTEGER NOT NULL,
            sent_at    REAL NOT NULL,
            PRIMARY KEY (request_id, broker_id)
        );
CREATE TABLE match_requests (
    id                  TEXT PRIMARY KEY,
    broker_id           INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id           TEXT NOT NULL REFERENCES clients(id),
    requirements_summary TEXT NOT NULL DEFAULT '',
    urgency             TEXT NOT NULL DEFAULT 'normal',
    status              TEXT NOT NULL DEFAULT 'open',
    closed_reason       TEXT,
    group_message_id    INTEGER,
    responses_seen_at   REAL,
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
, expires_at REAL, requirements_snapshot TEXT, change_count INTEGER NOT NULL DEFAULT 0, pending_sync INTEGER NOT NULL DEFAULT 0, last_change_at REAL, closed_at REAL, close_notified_at REAL, pending_urgency INTEGER NOT NULL DEFAULT 0);
CREATE TABLE match_responses (
    id                  TEXT PRIMARY KEY,
    request_id          TEXT NOT NULL REFERENCES match_requests(id),
    responder_broker_id INTEGER NOT NULL,
    responder_username  TEXT,
    listing_id          TEXT,
    listing_ids         TEXT NOT NULL DEFAULT '[]',
    match_scores        TEXT NOT NULL DEFAULT '{}',
    messages            TEXT NOT NULL DEFAULT '[]',
    requester_consent   INTEGER NOT NULL DEFAULT 0,
    responder_consent   INTEGER NOT NULL DEFAULT 0,
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
, slot_expires_at REAL, struck_listing_ids TEXT NOT NULL DEFAULT '[]', decline_count INTEGER NOT NULL DEFAULT 0);
CREATE TABLE match_slot_history (
            request_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            held_at REAL NOT NULL,
            PRIMARY KEY (request_id, broker_id)
        );
CREATE TABLE match_waitlist (
            request_id  TEXT NOT NULL,
            broker_id   INTEGER NOT NULL,
            asked_at    REAL NOT NULL,
            notified_at REAL,
            PRIMARY KEY (request_id, broker_id)
        );
CREATE TABLE outbox_notifications (
            id         TEXT PRIMARY KEY,
            ntype      TEXT NOT NULL,
            request_id TEXT,
            payload    TEXT NOT NULL DEFAULT '{}',
            created_at REAL NOT NULL,
            sent_at    REAL
        );
CREATE TABLE paste_drafts (
    id                    TEXT PRIMARY KEY,
    broker_id             INTEGER NOT NULL REFERENCES brokers(user_id),
    chat_id               INTEGER NOT NULL,
    raw_text              TEXT NOT NULL DEFAULT '',
    photo_file_ids        TEXT NOT NULL DEFAULT '[]',
    source                TEXT NOT NULL DEFAULT 'text',
    forward_source        TEXT,
    reply_to_message_id   INTEGER,
    created_at            REAL NOT NULL,
    expires_at            REAL NOT NULL
);
CREATE TABLE paste_photo_holds (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    photo_file_ids TEXT NOT NULL DEFAULT '[]',
    created_at     REAL NOT NULL,
    expires_at     REAL NOT NULL
);
CREATE TABLE pending_checklist (
    id        TEXT PRIMARY KEY,
    broker_id INTEGER NOT NULL REFERENCES brokers(user_id),
    kind      TEXT NOT NULL,
    ref_id    TEXT NOT NULL,
    label     TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE pilot_fee_waivers (deal_id TEXT PRIMARY KEY, round_no INTEGER NOT NULL, waived_at REAL NOT NULL);
CREATE TABLE pilot_mode (id INTEGER PRIMARY KEY CHECK (id = 1), enabled INTEGER NOT NULL DEFAULT 0, changed_by INTEGER, changed_at REAL, round_no INTEGER NOT NULL DEFAULT 0);
CREATE TABLE pilot_mode_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, changed_by INTEGER NOT NULL, changed_at REAL NOT NULL, enabled INTEGER NOT NULL);
CREATE TABLE pilot_off_confirmations (broker_id INTEGER PRIMARY KEY, expires_at REAL NOT NULL);
CREATE TABLE pilot_round_usage (round_no INTEGER NOT NULL, broker_id INTEGER NOT NULL, used_at REAL NOT NULL, ended_at REAL, PRIMARY KEY (round_no, broker_id));
CREATE TABLE premium_requests (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    tier_requested TEXT NOT NULL DEFAULT 'pro',
    status         TEXT NOT NULL DEFAULT 'pending',
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL,
    decided_at     REAL
);
CREATE TABLE referral_rewards (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            broker_id  INTEGER NOT NULL,
            months     INTEGER NOT NULL DEFAULT 1,
            granted_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            reason     TEXT
        );
CREATE TABLE referrals (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            inviter_id     INTEGER NOT NULL,
            invitee_id     INTEGER NOT NULL,
            created_at     REAL NOT NULL,
            qualified_at   REAL,
            reward_claimed INTEGER NOT NULL DEFAULT 0,
            fraud_flag     INTEGER NOT NULL DEFAULT 0,
            fraud_reason   TEXT,
            UNIQUE(invitee_id)
        );
CREATE TABLE reminder_log (
    kind TEXT NOT NULL,
    ref_id TEXT NOT NULL,
    window_key TEXT NOT NULL,
    broker_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    sent_at REAL,
    UNIQUE (kind, ref_id, window_key)
);
CREATE TABLE renter_ai_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            renter_telegram_id INTEGER NOT NULL,
            called_at REAL NOT NULL
        );
CREATE TABLE renter_drafts (
            renter_telegram_id INTEGER PRIMARY KEY,
            token TEXT NOT NULL,
            step TEXT NOT NULL,
            parsed_fields TEXT NOT NULL DEFAULT '{}',
            original_text TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'en',
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            expires_at REAL NOT NULL
        );
CREATE TABLE renter_message_queue (
            id TEXT PRIMARY KEY, renter_telegram_id INTEGER NOT NULL, request_id TEXT,
            kind TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}', created_at REAL NOT NULL,
            sent_at REAL
        );
CREATE TABLE renter_page_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, page_token TEXT NOT NULL REFERENCES renter_suggestion_pages(token),
            listing_id TEXT, kind TEXT NOT NULL CHECK(kind IN ('open','click_listing','open_photo','choose_broker')),
            created_at REAL NOT NULL
        );
CREATE TABLE renter_requests (
            id TEXT PRIMARY KEY,
            renter_telegram_id INTEGER NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            phone TEXT,
            parsed_fields TEXT NOT NULL DEFAULT '{}',
            original_text TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'vi',
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','proposed','chosen','closed','expired')),
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            match_request_ids TEXT NOT NULL DEFAULT '[]',
            chosen_broker_id INTEGER
        , board_message_id INTEGER, board_closed_at REAL, board_text_hash TEXT);
CREATE TABLE renter_shadow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL REFERENCES renter_requests(id),
            run_at REAL NOT NULL, listing_ids_scores TEXT NOT NULL DEFAULT '[]'
        );
CREATE TABLE renter_suggestion_pages (
            token TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES renter_requests(id),
            expires_at REAL NOT NULL
        );
CREATE TABLE report_penalties (
            token      TEXT PRIMARY KEY,
            listing_id TEXT NOT NULL,
            report_id  INTEGER,
            reason     TEXT NOT NULL,
            created_at REAL NOT NULL
        , broker_id INTEGER, applied_at REAL, banned_until REAL, revoked_at REAL);
CREATE TABLE send_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            request_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            payload TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued','sent','failed')),
            attempts INTEGER NOT NULL DEFAULT 0,
            next_try_at REAL NOT NULL,
            sent_at REAL
        , attempted_at REAL);
CREATE TABLE share_bookings (
    id             TEXT PRIMARY KEY,
    token          TEXT NOT NULL REFERENCES share_pages(token),
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    listing_id     TEXT,
    name           TEXT NOT NULL DEFAULT '',
    phone          TEXT NOT NULL DEFAULT '',
    preferred_date TEXT NOT NULL DEFAULT '',
    note           TEXT NOT NULL DEFAULT '',
    status         TEXT NOT NULL DEFAULT 'new',
    created_at     REAL NOT NULL
);
CREATE TABLE share_pages (
    token       TEXT PRIMARY KEY,
    broker_id   INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id   TEXT,
    listing_ids TEXT NOT NULL DEFAULT '[]',
    title       TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL,
    expires_at  REAL NOT NULL,
    view_count  INTEGER NOT NULL DEFAULT 0
, cancelled_at REAL, lang TEXT NOT NULL DEFAULT 'vi');
INSERT INTO "share_pages" VALUES('x',1002,'cli:31a2d608ff6a','[]','x',1.79342040157780040487e+09,1.79601240157780033257e+09,0,NULL,'x');
CREATE TABLE spam_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id  INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE spam_strikes (
    broker_id    INTEGER PRIMARY KEY,
    strikes      INTEGER NOT NULL DEFAULT 0,
    last_strike_at REAL,
    muted_until  REAL NOT NULL DEFAULT 0,
    banned       INTEGER NOT NULL DEFAULT 0,
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL
);
CREATE TABLE stale_review_rounds (
            round_key TEXT PRIMARY KEY, broker_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL, started_at REAL NOT NULL,
            listing_ids TEXT NOT NULL DEFAULT '[]',
            passed_ids TEXT NOT NULL DEFAULT '[]',
            skipped_ids TEXT NOT NULL DEFAULT '[]',
            updated_count INTEGER NOT NULL DEFAULT 0,
            skipped_count INTEGER NOT NULL DEFAULT 0,
            expired_at REAL
        );
CREATE TABLE templates (
    id         TEXT PRIMARY KEY,
    broker_id  INTEGER NOT NULL REFERENCES brokers(user_id),
    name       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE tg_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id  TEXT NOT NULL REFERENCES tg_listings(id),
    old_status  TEXT,
    new_status  TEXT,
    changed_by  TEXT NOT NULL DEFAULT 'broker',
    created_at  REAL NOT NULL
);
CREATE TABLE tg_listings (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    raw_text       TEXT NOT NULL DEFAULT '',
    photo_file_ids TEXT NOT NULL DEFAULT '[]',
    parsed         TEXT NOT NULL DEFAULT '{}',
    missing_fields TEXT NOT NULL DEFAULT '[]',
    status         TEXT NOT NULL DEFAULT 'draft',
    view_count     INTEGER NOT NULL DEFAULT 0,
    inquiry_count  INTEGER NOT NULL DEFAULT 0,
    duplicate_of   TEXT,
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
, content_hash TEXT, saved_post TEXT NOT NULL DEFAULT '', photo_urls TEXT NOT NULL DEFAULT '[]', photo_hashes TEXT NOT NULL DEFAULT '{}', photo_phashes TEXT NOT NULL DEFAULT '{}', confirmed_at REAL, private_note TEXT NOT NULL DEFAULT '', photos TEXT NOT NULL DEFAULT '[]', saved_post_meta TEXT NOT NULL DEFAULT '{}');
INSERT INTO "tg_listings" VALUES('tg:5152369694d2',1002,'x','[]','{"district": "Sơn Trà", "bedrooms": 1, "price_vnd": 18000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79216351844040389096e+09,1.79236673605745338022e+09,'x','{}','[]','{}','{}',1792223829.0,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:439f581f9320',1002,'x','[]','{"district": "Sơn Trà", "bedrooms": 2, "price_vnd": 20000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79216395254548039872e+09,1.79236671830751470579e+09,'x','{}','[]','{}','{}',1792223829.0,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:622fd3b0d39a',1002,'','[]','{"district": "Hải Châu", "bedrooms": 2, "price_vnd": 10000000.0}','[]','submitted',0,0,NULL,1.79216396010360057289e+09,1.79246393458123920439e+09,'x','{}','[]','{}','{}',1792223829.0,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:d6e5e014f6d0',1002,'[]','[]','{"district": "Sơn Trà", "ward": "An Hải Bắc", "bedrooms": 4.0, "price_vnd": 15500000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79237158021820857101e+09,1.79334267327058487495e+09,NULL,'{}','[]','{}','{}',1.79237158021820857101e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:8b2a06abd03f',1002,'[]','[]','{"district": "Sơn Trà", "ward": null, "bedrooms": 1.0, "price_vnd": 20000000.0, "property_type": "studio"}','[]','submitted',0,0,NULL,1.79238449136997690658e+09,1.79238450227012240389e+09,NULL,'','[]','{}','{}',1.79238449136997690658e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:aadf51f73452',1002,'[]','[]','{"district": "Ngũ Hành Sơn", "ward": null, "bedrooms": 2.0, "price_vnd": 30000000.0, "property_type": "villa"}','[]','submitted',0,0,NULL,1.79238450227512213785e+09,1.79238451625292398716e+09,NULL,'','[]','{}','{}',1.79238450227512213785e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:45a4794a2c00',1002,'[]','[]','{"district": "Hải Châu", "ward": null, "bedrooms": 1.0, "price_vnd": 17000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238451625852253101e+09,1.79238452984034024595e+09,NULL,'','[]','{}','{}',1.79238451625852253101e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:3e5bb077242d',1002,'[]','[]','{"district": "Sơn Trà", "ward": null, "bedrooms": 1.0, "price_vnd": 12500000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238452984633678255e+09,1.79238454268945961445e+09,NULL,'','[]','{}','{}',1.79238452984633678255e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:aa0add392e26',1002,'[]','[]','{"district": "Ngũ Hành Sơn", "ward": null, "bedrooms": 2.0, "price_vnd": 20000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238454269446112476e+09,1.79334469783551808674e+09,NULL,'{}','[]','{}','{}',1.79238454269446112476e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:0f1b731cad5b',1002,'[]','[]','{"district": "Hải Châu", "ward": null, "bedrooms": 3.0, "price_vnd": 36000000.0, "property_type": "house"}','[]','submitted',0,0,NULL,1.79238455505421949709e+09,1.79281063728322838102e+09,NULL,'{}','[]','{}','{}',1.79238455505421949709e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:b87c80d65484',1002,'[]','[]','{"district": "Thanh Khê", "ward": null, "bedrooms": 3.0, "price_vnd": 35000000.0, "property_type": "house"}','[]','submitted',0,0,NULL,1.79238456663659100343e+09,1.79238458029610185917e+09,NULL,'','[]','{}','{}',1.79238456663659100343e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:f66d94f86148',1002,'[]','[]','{"district": "Sơn Trà", "ward": null, "bedrooms": 1.0, "price_vnd": 21000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238458030110336949e+09,1.7923845932077265175e+09,NULL,'','[]','{}','{}',1.79238458030110336949e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:cb96c2be80d9',1002,'[]','[]','{"district": "Cẩm Lệ", "ward": null, "bedrooms": 2.0, "price_vnd": 24000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238459321272731727e+09,1.79240303796011835046e+09,NULL,'','[]','{}','{}',1.79238459321272731727e+09,'','[]','{}');
INSERT INTO "tg_listings" VALUES('tg:e95909ffdd71',1002,'[]','[]','{"district": "Liên Chiểu", "ward": null, "bedrooms": 2.0, "price_vnd": 14000000.0, "property_type": "apartment"}','[]','submitted',0,0,NULL,1.79238460685305733832e+09,1.79238831471721615784e+09,NULL,'{}','[]','{}','{}',1.79238460685305733832e+09,'','[]','{}');
CREATE TABLE trial_usage (
    broker_id  INTEGER NOT NULL,
    feature    TEXT NOT NULL,
    used_count INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL,
    PRIMARY KEY (broker_id, feature)
);
CREATE TABLE viewings (
    id          TEXT PRIMARY KEY,
    broker_id   INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id   TEXT,
    client_name TEXT NOT NULL DEFAULT '',
    listing_id  TEXT,
    listing_ids TEXT NOT NULL DEFAULT '[]',
    scheduled_at REAL NOT NULL,
    status      TEXT NOT NULL DEFAULT 'scheduled',
    notes       TEXT NOT NULL DEFAULT '',
    feedback    TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE TABLE write_keys (
    broker_id INTEGER NOT NULL, key TEXT NOT NULL, route TEXT NOT NULL,
    body_hash TEXT NOT NULL, status_code INTEGER, response TEXT,
    created_at REAL NOT NULL, PRIMARY KEY (broker_id, key)
);
CREATE INDEX idx_listings_broker ON tg_listings(broker_id);
CREATE INDEX idx_listings_status ON tg_listings(status);
CREATE INDEX idx_listings_broker_status_created
    ON tg_listings(broker_id, status, created_at);
CREATE INDEX idx_events_listing ON tg_events(listing_id);
CREATE INDEX idx_clients_broker ON clients(broker_id);
CREATE INDEX idx_clients_status ON clients(status);
CREATE INDEX idx_viewings_broker ON viewings(broker_id);
CREATE INDEX idx_viewings_sched ON viewings(scheduled_at);
CREATE INDEX idx_viewings_broker_status_sched
    ON viewings(broker_id, status, scheduled_at);
CREATE INDEX idx_viewings_client ON viewings(client_id);
CREATE INDEX idx_deals_broker ON deals(broker_id);
CREATE INDEX idx_deals_closed ON deals(closed_at);
CREATE INDEX idx_deals_broker_closed ON deals(broker_id, closed_at);
CREATE INDEX idx_templates_broker ON templates(broker_id);
CREATE INDEX idx_mreq_broker ON match_requests(broker_id);
CREATE INDEX idx_mreq_status ON match_requests(status);
CREATE INDEX idx_mreq_groupmsg ON match_requests(group_message_id);
CREATE INDEX idx_mreq_broker_client_status
    ON match_requests(broker_id, client_id, status);
CREATE INDEX idx_mresp_request ON match_responses(request_id);
CREATE UNIQUE INDEX idx_mresp_unique
    ON match_responses(request_id, responder_broker_id);
CREATE INDEX idx_pcl_broker ON pending_checklist(broker_id);
CREATE UNIQUE INDEX idx_pcl_unique
    ON pending_checklist(broker_id, kind, ref_id);
CREATE INDEX idx_premreq_broker ON premium_requests(broker_id);
CREATE INDEX idx_premreq_status ON premium_requests(status);
CREATE INDEX idx_premreq_broker_status
    ON premium_requests(broker_id, status);
CREATE INDEX idx_spamev_broker_time
    ON spam_events(broker_id, created_at);
CREATE INDEX idx_sharepages_broker ON share_pages(broker_id);
CREATE INDEX idx_sharebookings_token ON share_bookings(token);
CREATE INDEX idx_sharebookings_broker ON share_bookings(broker_id);
CREATE INDEX idx_clients_urgency ON clients(urgency);
CREATE INDEX idx_outbox_unsent ON outbox_notifications(sent_at) WHERE sent_at IS NULL;
CREATE INDEX idx_refresh_log_listing ON listing_refresh_log(listing_id);
CREATE INDEX idx_refresh_log_broker_time ON listing_refresh_log(broker_id, created_at);
CREATE INDEX idx_reports_broker ON listing_reports(broker_id, reviewed);
CREATE INDEX idx_reports_listing ON listing_reports(listing_id);
CREATE INDEX idx_referrals_inviter ON referrals(inviter_id);
CREATE INDEX idx_referral_rewards_broker ON referral_rewards(broker_id, expires_at);
CREATE INDEX idx_reminder_log_broker_kind_sent
    ON reminder_log(broker_id, kind, sent_at);
CREATE INDEX idx_deal_audit_at ON deal_audit(at DESC);
CREATE INDEX idx_deal_audit_broker_at ON deal_audit(broker_id, at DESC);
CREATE INDEX idx_renter_req_account_status
            ON renter_requests(renter_telegram_id, status);
CREATE INDEX idx_renter_req_created
            ON renter_requests(renter_telegram_id, created_at);
CREATE UNIQUE INDEX idx_renter_one_open
            ON renter_requests(renter_telegram_id) WHERE status = 'open';
CREATE INDEX idx_renter_page_request ON renter_suggestion_pages(request_id);
CREATE INDEX idx_renter_shadow_request ON renter_shadow_runs(request_id);
CREATE INDEX idx_renter_events_page ON renter_page_events(page_token);
CREATE INDEX idx_renter_queue_unsent
            ON renter_message_queue(sent_at) WHERE sent_at IS NULL;
CREATE UNIQUE INDEX idx_stale_review_round_key ON stale_review_rounds(round_key);
CREATE INDEX idx_paste_drafts_broker_expiry
    ON paste_drafts(broker_id, expires_at, created_at);
CREATE INDEX idx_paste_photo_holds_broker_expiry
    ON paste_photo_holds(broker_id, expires_at);
CREATE INDEX idx_renter_ai_account_time
            ON renter_ai_calls(renter_telegram_id, called_at);
CREATE UNIQUE INDEX idx_send_queue_unique
            ON send_queue(request_id, broker_id, kind);
CREATE INDEX idx_send_queue_due
            ON send_queue(status, next_try_at);
CREATE TRIGGER "typechk_brokers_last_match_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."last_match_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.last_match_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_last_match_at_upd" BEFORE UPDATE OF "last_match_at" ON "brokers" WHEN typeof(NEW."last_match_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.last_match_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_created_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_created_at_upd" BEFORE UPDATE OF "created_at" ON "brokers" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_updated_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "brokers" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_tier_expires_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."tier_expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.tier_expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_tier_expires_at_upd" BEFORE UPDATE OF "tier_expires_at" ON "brokers" WHEN typeof(NEW."tier_expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.tier_expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_refresh_cooldown_until_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."refresh_cooldown_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.refresh_cooldown_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_refresh_cooldown_until_upd" BEFORE UPDATE OF "refresh_cooldown_until" ON "brokers" WHEN typeof(NEW."refresh_cooldown_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.refresh_cooldown_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_budget_min_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."budget_min") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.budget_min must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_budget_min_upd" BEFORE UPDATE OF "budget_min" ON "clients" WHEN typeof(NEW."budget_min") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.budget_min must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_budget_max_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."budget_max") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.budget_max must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_budget_max_upd" BEFORE UPDATE OF "budget_max" ON "clients" WHEN typeof(NEW."budget_max") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.budget_max must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_bedrooms_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."bedrooms") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.bedrooms must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_bedrooms_upd" BEFORE UPDATE OF "bedrooms" ON "clients" WHEN typeof(NEW."bedrooms") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.bedrooms must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_created_at_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_created_at_upd" BEFORE UPDATE OF "created_at" ON "clients" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_updated_at_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "clients" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_last_contact_at_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."last_contact_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.last_contact_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_last_contact_at_upd" BEFORE UPDATE OF "last_contact_at" ON "clients" WHEN typeof(NEW."last_contact_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.last_contact_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_commission_vnd_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."commission_vnd") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.commission_vnd must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_commission_vnd_upd" BEFORE UPDATE OF "commission_vnd" ON "deals" WHEN typeof(NEW."commission_vnd") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.commission_vnd must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_closed_at_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_closed_at_upd" BEFORE UPDATE OF "closed_at" ON "deals" WHEN typeof(NEW."closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_created_at_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_created_at_upd" BEFORE UPDATE OF "created_at" ON "deals" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_updated_at_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "deals" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_listing_refresh_log_created_at_ins" BEFORE INSERT ON "listing_refresh_log" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'listing_refresh_log.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_listing_refresh_log_created_at_upd" BEFORE UPDATE OF "created_at" ON "listing_refresh_log" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'listing_refresh_log.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_listing_reports_created_at_ins" BEFORE INSERT ON "listing_reports" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'listing_reports.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_listing_reports_created_at_upd" BEFORE UPDATE OF "created_at" ON "listing_reports" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'listing_reports.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_notifications_sent_at_ins" BEFORE INSERT ON "match_notifications" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_notifications.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_notifications_sent_at_upd" BEFORE UPDATE OF "sent_at" ON "match_notifications" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_notifications.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_responses_seen_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."responses_seen_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.responses_seen_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_responses_seen_at_upd" BEFORE UPDATE OF "responses_seen_at" ON "match_requests" WHEN typeof(NEW."responses_seen_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.responses_seen_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_created_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_created_at_upd" BEFORE UPDATE OF "created_at" ON "match_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_updated_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "match_requests" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_expires_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "match_requests" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_created_at_ins" BEFORE INSERT ON "match_responses" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_created_at_upd" BEFORE UPDATE OF "created_at" ON "match_responses" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_updated_at_ins" BEFORE INSERT ON "match_responses" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "match_responses" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_outbox_notifications_created_at_ins" BEFORE INSERT ON "outbox_notifications" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'outbox_notifications.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_outbox_notifications_created_at_upd" BEFORE UPDATE OF "created_at" ON "outbox_notifications" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'outbox_notifications.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_outbox_notifications_sent_at_ins" BEFORE INSERT ON "outbox_notifications" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'outbox_notifications.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_outbox_notifications_sent_at_upd" BEFORE UPDATE OF "sent_at" ON "outbox_notifications" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'outbox_notifications.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pending_checklist_created_at_ins" BEFORE INSERT ON "pending_checklist" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pending_checklist.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pending_checklist_created_at_upd" BEFORE UPDATE OF "created_at" ON "pending_checklist" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pending_checklist.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pending_checklist_updated_at_ins" BEFORE INSERT ON "pending_checklist" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pending_checklist.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pending_checklist_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "pending_checklist" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pending_checklist.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_created_at_ins" BEFORE INSERT ON "premium_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_created_at_upd" BEFORE UPDATE OF "created_at" ON "premium_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_updated_at_ins" BEFORE INSERT ON "premium_requests" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "premium_requests" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_decided_at_ins" BEFORE INSERT ON "premium_requests" WHEN typeof(NEW."decided_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.decided_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_premium_requests_decided_at_upd" BEFORE UPDATE OF "decided_at" ON "premium_requests" WHEN typeof(NEW."decided_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'premium_requests.decided_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referral_rewards_granted_at_ins" BEFORE INSERT ON "referral_rewards" WHEN typeof(NEW."granted_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referral_rewards.granted_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referral_rewards_granted_at_upd" BEFORE UPDATE OF "granted_at" ON "referral_rewards" WHEN typeof(NEW."granted_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referral_rewards.granted_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referral_rewards_expires_at_ins" BEFORE INSERT ON "referral_rewards" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referral_rewards.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referral_rewards_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "referral_rewards" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referral_rewards.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referrals_created_at_ins" BEFORE INSERT ON "referrals" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referrals.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referrals_created_at_upd" BEFORE UPDATE OF "created_at" ON "referrals" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referrals.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referrals_qualified_at_ins" BEFORE INSERT ON "referrals" WHEN typeof(NEW."qualified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referrals.qualified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_referrals_qualified_at_upd" BEFORE UPDATE OF "qualified_at" ON "referrals" WHEN typeof(NEW."qualified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'referrals.qualified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_created_at_ins" BEFORE INSERT ON "report_penalties" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_created_at_upd" BEFORE UPDATE OF "created_at" ON "report_penalties" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_applied_at_ins" BEFORE INSERT ON "report_penalties" WHEN typeof(NEW."applied_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.applied_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_applied_at_upd" BEFORE UPDATE OF "applied_at" ON "report_penalties" WHEN typeof(NEW."applied_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.applied_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_banned_until_ins" BEFORE INSERT ON "report_penalties" WHEN typeof(NEW."banned_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.banned_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_banned_until_upd" BEFORE UPDATE OF "banned_until" ON "report_penalties" WHEN typeof(NEW."banned_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.banned_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_revoked_at_ins" BEFORE INSERT ON "report_penalties" WHEN typeof(NEW."revoked_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.revoked_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_report_penalties_revoked_at_upd" BEFORE UPDATE OF "revoked_at" ON "report_penalties" WHEN typeof(NEW."revoked_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'report_penalties.revoked_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_bookings_created_at_ins" BEFORE INSERT ON "share_bookings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_bookings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_bookings_created_at_upd" BEFORE UPDATE OF "created_at" ON "share_bookings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_bookings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_created_at_ins" BEFORE INSERT ON "share_pages" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_created_at_upd" BEFORE UPDATE OF "created_at" ON "share_pages" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_expires_at_ins" BEFORE INSERT ON "share_pages" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "share_pages" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_events_created_at_ins" BEFORE INSERT ON "spam_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_events_created_at_upd" BEFORE UPDATE OF "created_at" ON "spam_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_last_strike_at_ins" BEFORE INSERT ON "spam_strikes" WHEN typeof(NEW."last_strike_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.last_strike_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_last_strike_at_upd" BEFORE UPDATE OF "last_strike_at" ON "spam_strikes" WHEN typeof(NEW."last_strike_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.last_strike_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_muted_until_ins" BEFORE INSERT ON "spam_strikes" WHEN typeof(NEW."muted_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.muted_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_muted_until_upd" BEFORE UPDATE OF "muted_until" ON "spam_strikes" WHEN typeof(NEW."muted_until") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.muted_until must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_created_at_ins" BEFORE INSERT ON "spam_strikes" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_created_at_upd" BEFORE UPDATE OF "created_at" ON "spam_strikes" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_updated_at_ins" BEFORE INSERT ON "spam_strikes" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_spam_strikes_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "spam_strikes" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'spam_strikes.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_templates_created_at_ins" BEFORE INSERT ON "templates" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'templates.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_templates_created_at_upd" BEFORE UPDATE OF "created_at" ON "templates" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'templates.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_templates_updated_at_ins" BEFORE INSERT ON "templates" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'templates.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_templates_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "templates" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'templates.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_events_created_at_ins" BEFORE INSERT ON "tg_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_events_created_at_upd" BEFORE UPDATE OF "created_at" ON "tg_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_created_at_ins" BEFORE INSERT ON "tg_listings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_created_at_upd" BEFORE UPDATE OF "created_at" ON "tg_listings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_updated_at_ins" BEFORE INSERT ON "tg_listings" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "tg_listings" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_confirmed_at_ins" BEFORE INSERT ON "tg_listings" WHEN typeof(NEW."confirmed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.confirmed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_tg_listings_confirmed_at_upd" BEFORE UPDATE OF "confirmed_at" ON "tg_listings" WHEN typeof(NEW."confirmed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'tg_listings.confirmed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_trial_usage_used_count_ins" BEFORE INSERT ON "trial_usage" WHEN typeof(NEW."used_count") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'trial_usage.used_count must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_trial_usage_used_count_upd" BEFORE UPDATE OF "used_count" ON "trial_usage" WHEN typeof(NEW."used_count") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'trial_usage.used_count must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_trial_usage_updated_at_ins" BEFORE INSERT ON "trial_usage" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'trial_usage.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_trial_usage_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "trial_usage" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'trial_usage.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_scheduled_at_ins" BEFORE INSERT ON "viewings" WHEN typeof(NEW."scheduled_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.scheduled_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_scheduled_at_upd" BEFORE UPDATE OF "scheduled_at" ON "viewings" WHEN typeof(NEW."scheduled_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.scheduled_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_created_at_ins" BEFORE INSERT ON "viewings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_created_at_upd" BEFORE UPDATE OF "created_at" ON "viewings" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_updated_at_ins" BEFORE INSERT ON "viewings" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_viewings_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "viewings" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'viewings.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_cancelled_at_ins" BEFORE INSERT ON "share_pages" WHEN typeof(NEW."cancelled_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.cancelled_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_share_pages_cancelled_at_upd" BEFORE UPDATE OF "cancelled_at" ON "share_pages" WHEN typeof(NEW."cancelled_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'share_pages.cancelled_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_received_at_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."received_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.received_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_received_at_upd" BEFORE UPDATE OF "received_at" ON "deals" WHEN typeof(NEW."received_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.received_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_write_keys_created_at_ins" BEFORE INSERT ON "write_keys" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'write_keys.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_write_keys_created_at_upd" BEFORE UPDATE OF "created_at" ON "write_keys" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'write_keys.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_last_seen_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."last_seen_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.last_seen_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_last_seen_at_upd" BEFORE UPDATE OF "last_seen_at" ON "brokers" WHEN typeof(NEW."last_seen_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.last_seen_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_bill_sent_at_ins" BEFORE INSERT ON "deals" WHEN typeof(NEW."bill_sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.bill_sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_deals_bill_sent_at_upd" BEFORE UPDATE OF "bill_sent_at" ON "deals" WHEN typeof(NEW."bill_sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'deals.bill_sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_waitlist_asked_at_ins" BEFORE INSERT ON "match_waitlist" WHEN typeof(NEW."asked_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_waitlist.asked_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_waitlist_asked_at_upd" BEFORE UPDATE OF "asked_at" ON "match_waitlist" WHEN typeof(NEW."asked_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_waitlist.asked_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_waitlist_notified_at_ins" BEFORE INSERT ON "match_waitlist" WHEN typeof(NEW."notified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_waitlist.notified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_waitlist_notified_at_upd" BEFORE UPDATE OF "notified_at" ON "match_waitlist" WHEN typeof(NEW."notified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_waitlist.notified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_reminder_log_created_at_ins" BEFORE INSERT ON "reminder_log" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'reminder_log.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_reminder_log_created_at_upd" BEFORE UPDATE OF "created_at" ON "reminder_log" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'reminder_log.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_reminder_log_sent_at_ins" BEFORE INSERT ON "reminder_log" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'reminder_log.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_reminder_log_sent_at_upd" BEFORE UPDATE OF "sent_at" ON "reminder_log" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'reminder_log.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_message_queue_created_at_ins" BEFORE INSERT ON "renter_message_queue" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_message_queue.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_message_queue_created_at_upd" BEFORE UPDATE OF "created_at" ON "renter_message_queue" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_message_queue.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_message_queue_sent_at_ins" BEFORE INSERT ON "renter_message_queue" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_message_queue.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_message_queue_sent_at_upd" BEFORE UPDATE OF "sent_at" ON "renter_message_queue" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_message_queue.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_page_events_created_at_ins" BEFORE INSERT ON "renter_page_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_page_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_page_events_created_at_upd" BEFORE UPDATE OF "created_at" ON "renter_page_events" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_page_events.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_created_at_ins" BEFORE INSERT ON "renter_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_created_at_upd" BEFORE UPDATE OF "created_at" ON "renter_requests" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_expires_at_ins" BEFORE INSERT ON "renter_requests" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "renter_requests" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_shadow_runs_run_at_ins" BEFORE INSERT ON "renter_shadow_runs" WHEN typeof(NEW."run_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_shadow_runs.run_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_shadow_runs_run_at_upd" BEFORE UPDATE OF "run_at" ON "renter_shadow_runs" WHEN typeof(NEW."run_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_shadow_runs.run_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_suggestion_pages_expires_at_ins" BEFORE INSERT ON "renter_suggestion_pages" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_suggestion_pages.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_suggestion_pages_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "renter_suggestion_pages" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_suggestion_pages.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_stale_review_rounds_started_at_ins" BEFORE INSERT ON "stale_review_rounds" WHEN typeof(NEW."started_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'stale_review_rounds.started_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_stale_review_rounds_started_at_upd" BEFORE UPDATE OF "started_at" ON "stale_review_rounds" WHEN typeof(NEW."started_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'stale_review_rounds.started_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_stale_review_rounds_expired_at_ins" BEFORE INSERT ON "stale_review_rounds" WHEN typeof(NEW."expired_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'stale_review_rounds.expired_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_stale_review_rounds_expired_at_upd" BEFORE UPDATE OF "expired_at" ON "stale_review_rounds" WHEN typeof(NEW."expired_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'stale_review_rounds.expired_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_fee_waivers_waived_at_ins" BEFORE INSERT ON "pilot_fee_waivers" WHEN typeof(NEW."waived_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_fee_waivers.waived_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_fee_waivers_waived_at_upd" BEFORE UPDATE OF "waived_at" ON "pilot_fee_waivers" WHEN typeof(NEW."waived_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_fee_waivers.waived_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_mode_changed_at_ins" BEFORE INSERT ON "pilot_mode" WHEN typeof(NEW."changed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_mode.changed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_mode_changed_at_upd" BEFORE UPDATE OF "changed_at" ON "pilot_mode" WHEN typeof(NEW."changed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_mode.changed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_mode_audit_changed_at_ins" BEFORE INSERT ON "pilot_mode_audit" WHEN typeof(NEW."changed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_mode_audit.changed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_mode_audit_changed_at_upd" BEFORE UPDATE OF "changed_at" ON "pilot_mode_audit" WHEN typeof(NEW."changed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_mode_audit.changed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_off_confirmations_expires_at_ins" BEFORE INSERT ON "pilot_off_confirmations" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_off_confirmations.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_off_confirmations_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "pilot_off_confirmations" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_off_confirmations.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_round_usage_used_at_ins" BEFORE INSERT ON "pilot_round_usage" WHEN typeof(NEW."used_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_round_usage.used_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_round_usage_used_at_upd" BEFORE UPDATE OF "used_at" ON "pilot_round_usage" WHEN typeof(NEW."used_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_round_usage.used_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_round_usage_ended_at_ins" BEFORE INSERT ON "pilot_round_usage" WHEN typeof(NEW."ended_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_round_usage.ended_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_pilot_round_usage_ended_at_upd" BEFORE UPDATE OF "ended_at" ON "pilot_round_usage" WHEN typeof(NEW."ended_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'pilot_round_usage.ended_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_drafts_created_at_ins" BEFORE INSERT ON "paste_drafts" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_drafts.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_drafts_created_at_upd" BEFORE UPDATE OF "created_at" ON "paste_drafts" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_drafts.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_drafts_expires_at_ins" BEFORE INSERT ON "paste_drafts" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_drafts.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_drafts_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "paste_drafts" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_drafts.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_photo_holds_created_at_ins" BEFORE INSERT ON "paste_photo_holds" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_photo_holds.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_photo_holds_created_at_upd" BEFORE UPDATE OF "created_at" ON "paste_photo_holds" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_photo_holds.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_photo_holds_expires_at_ins" BEFORE INSERT ON "paste_photo_holds" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_photo_holds.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_paste_photo_holds_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "paste_photo_holds" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'paste_photo_holds.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_noshow_at_ins" BEFORE INSERT ON "clients" WHEN typeof(NEW."noshow_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.noshow_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_clients_noshow_at_upd" BEFORE UPDATE OF "noshow_at" ON "clients" WHEN typeof(NEW."noshow_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'clients.noshow_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_last_change_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."last_change_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.last_change_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_last_change_at_upd" BEFORE UPDATE OF "last_change_at" ON "match_requests" WHEN typeof(NEW."last_change_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.last_change_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_closed_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_closed_at_upd" BEFORE UPDATE OF "closed_at" ON "match_requests" WHEN typeof(NEW."closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_close_notified_at_ins" BEFORE INSERT ON "match_requests" WHEN typeof(NEW."close_notified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.close_notified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_requests_close_notified_at_upd" BEFORE UPDATE OF "close_notified_at" ON "match_requests" WHEN typeof(NEW."close_notified_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_requests.close_notified_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_slot_expires_at_ins" BEFORE INSERT ON "match_responses" WHEN typeof(NEW."slot_expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.slot_expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_responses_slot_expires_at_upd" BEFORE UPDATE OF "slot_expires_at" ON "match_responses" WHEN typeof(NEW."slot_expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_responses.slot_expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_slot_history_held_at_ins" BEFORE INSERT ON "match_slot_history" WHEN typeof(NEW."held_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_slot_history.held_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_match_slot_history_held_at_upd" BEFORE UPDATE OF "held_at" ON "match_slot_history" WHEN typeof(NEW."held_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'match_slot_history.held_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_trial_ends_at_ins" BEFORE INSERT ON "brokers" WHEN typeof(NEW."trial_ends_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.trial_ends_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_brokers_trial_ends_at_upd" BEFORE UPDATE OF "trial_ends_at" ON "brokers" WHEN typeof(NEW."trial_ends_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'brokers.trial_ends_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_ai_calls_called_at_ins" BEFORE INSERT ON "renter_ai_calls" WHEN typeof(NEW."called_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_ai_calls.called_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_ai_calls_called_at_upd" BEFORE UPDATE OF "called_at" ON "renter_ai_calls" WHEN typeof(NEW."called_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_ai_calls.called_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_created_at_ins" BEFORE INSERT ON "renter_drafts" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_created_at_upd" BEFORE UPDATE OF "created_at" ON "renter_drafts" WHEN typeof(NEW."created_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.created_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_updated_at_ins" BEFORE INSERT ON "renter_drafts" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_updated_at_upd" BEFORE UPDATE OF "updated_at" ON "renter_drafts" WHEN typeof(NEW."updated_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.updated_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_expires_at_ins" BEFORE INSERT ON "renter_drafts" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_drafts_expires_at_upd" BEFORE UPDATE OF "expires_at" ON "renter_drafts" WHEN typeof(NEW."expires_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_drafts.expires_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_next_try_at_ins" BEFORE INSERT ON "send_queue" WHEN typeof(NEW."next_try_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.next_try_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_next_try_at_upd" BEFORE UPDATE OF "next_try_at" ON "send_queue" WHEN typeof(NEW."next_try_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.next_try_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_sent_at_ins" BEFORE INSERT ON "send_queue" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_sent_at_upd" BEFORE UPDATE OF "sent_at" ON "send_queue" WHEN typeof(NEW."sent_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.sent_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_board_closed_at_ins" BEFORE INSERT ON "renter_requests" WHEN typeof(NEW."board_closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.board_closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_renter_requests_board_closed_at_upd" BEFORE UPDATE OF "board_closed_at" ON "renter_requests" WHEN typeof(NEW."board_closed_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'renter_requests.board_closed_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_attempted_at_ins" BEFORE INSERT ON "send_queue" WHEN typeof(NEW."attempted_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.attempted_at must be a number (epoch seconds for times)'); END;
CREATE TRIGGER "typechk_send_queue_attempted_at_upd" BEFORE UPDATE OF "attempted_at" ON "send_queue" WHEN typeof(NEW."attempted_at") NOT IN ('real', 'integer', 'null') BEGIN SELECT RAISE(ABORT, 'send_queue.attempted_at must be a number (epoch seconds for times)'); END;
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('spam_events',8);
INSERT INTO "sqlite_sequence" VALUES('tg_events',962);
INSERT INTO "sqlite_sequence" VALUES('referrals',100);
INSERT INTO "sqlite_sequence" VALUES('listing_refresh_log',150);
INSERT INTO "sqlite_sequence" VALUES('listing_reports',410);
