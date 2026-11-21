# CB3: đột biến cho từng nhóm luật

Cách dùng ở cổng: sau khi có code, áp từng dòng (tìm, thay) lên bản sao, chạy test ghi ở cột cuối, test đó phải đỏ; trả code về rồi làm dòng kế.

Trạng thái (1/11, sau Codex vòng 2): chuỗi tìm/thay của 110/112 dòng đã viết lại khớp code hiện tại (đúng một chỗ trong tệp đích, vá xong biên dịch được); giữ nguyên ý và test bắt. Dòng 31, 32 giữ nguyên chuỗi cũ vì code không còn đích (xem báo cáo). Luật cho công cụ: mỗi ô tìm/thay đúng MỘT chuỗi trong dấu huyền, chuỗi tìm có `=` thì chuỗi thay cũng phải có `=`.

Viết tắt: `o`=test_cb3_outbox, `ti`=test_cb3_timing, `sh`=test_cb3_shortlist, `sc`=test_cb3_schedule, `pk`=test_cb3_pick, `pr`=test_cb3_privacy, `af`=test_cb3_after, `ui`=test_cb3_ui.

## Hàng đợi và gửi lại (mục 4)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 1 | `renter_notify.py` | `WHERE q.kind LIKE 'notice:%' AND q.sent_at IS NULL` | `WHERE q.kind LIKE '%' AND q.sent_at IS NULL` | gửi cả dòng cũ cho khách | o `test_the_old_row_is_not_sent_to_the_renter_and_stays_unsent` |
| 2 | `renter_notify.py` | `(0 if error_name == "RetryAfter" else 1)` | `(1 if error_name == "RetryAfter" else 1)` | 429 tính lần | o `test_retry_after_waits_as_told_and_costs_no_attempt`, `test_repeated_retry_after_never_gives_up` |
| 3 | `renter_notify.py` | `(float(retry_after or 0) if error_name == "RetryAfter"` | `(1.0 if error_name == "RetryAfter"` | không theo giờ Telegram | o `test_retry_after_waits_as_told_and_costs_no_attempt` |
| 4 | `renter_notify.py` | `attempts >= 5` | `attempts >= 6` | thử quá 5 lần | o `test_a_non_transient_error_backs_off_and_stops_after_five` |
| 5 | `renter_notify.py` | `30 * (2 ** (attempts - 1))` | `30` | không lùi dần | o `test_a_non_transient_error_backs_off_and_stops_after_five` |
| 6 | `renter_notify.py` | `now if error_name == "Forbidden" or` | `now if error_name == "Forbidden" and False or` | khách chặn bot vẫn thử lại | o `test_forbidden_stops_at_once` |
| 7 | `feat_renter_outbox.py` | `name = type(exc).__name__` | `name = type(exc).__name__; break` | một dòng lỗi chặn dòng sau | o `test_a_failing_row_does_not_block_the_next_one` |
| 8 | `feat_renter_outbox.py` | `except Exception as exc:` | `except KeyError as exc:` | lỗi lạ dừng cả job | o `test_a_plain_exception_does_not_stop_the_job` |
| 9 | `renter_notify.py` | `if not request or not _still_due(conn, row, request, now):` | `if not request:` | tin 2 giờ dời vẫn gửi; dòng của yêu cầu đã đóng vẫn gửi | ti `test_the_two_hour_message_moved_past_22_is_dropped_when_an_offer_came_at_0659`, o `test_a_row_of_a_closed_request_is_not_sent` |
| 10 | `renter_notify.py` | `made = 0` | `made = 0; now = __import__("time").time()` | đọc đồng hồ trong hàm thuần | o `test_plan_decides_from_the_time_it_is_given_not_from_a_clock`, `test_plan_ignores_a_late_world_clock` |
| 11 | `feat_renter.py` | `app.job_queue.run_repeating(renter_tick, interval=30, first=0)` | `app.job_queue.run_repeating(renter_tick, interval=30, first=0) if False else None` | bot môi giới gửi khách | o `test_the_application_really_schedules_the_tick_every_thirty_seconds` (hành vi: job có trong hàng đợi, 30 giây), cộng `test_the_job_is_registered_on_the_sale_bot_only` |

## Bảng tin, giờ yên lặng (mục 4)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 12 | `renter_notify.py` | `now >= offers[0]["created_at"] + 900` | `(now > offers[0]["created_at"] + 900) == True` | lệch biên 15 phút | ti `test_first_message_at_fifteen_minutes_counts_what_shows` |
| 13 | `renter_notify.py` | `offers[0]["created_at"] + 900` | `offers[0]["created_at"] + 840` | gửi sớm | ti `test_first_message_not_before_fifteen_minutes` |
| 14 | `renter_notify.py` | `previous[-1]["created_at"] + 10800` | `previous[-1]["created_at"] + 7200` | nhịp ngắn | ti `test_the_next_message_waits_three_hours` |
| 15 | `renter_notify.py` | `if not listing or listing["status"] not in ("submitted", "uncertain", "active"):` | `if not listing:` | tính cả căn ẩn | ti `test_a_hidden_home_is_not_counted`, `test_nothing_is_sent_when_nothing_shows` |
| 16 | `renter_notify.py` | `if not cur.rowcount:` | `if False:` | gửi trùng | ti `test_two_ticks_do_not_send_twice`, `test_no_offer_is_sent_only_once` |
| 17 | `renter_notify.py` | `now >= request["created_at"] + 7200` | `now >= request["created_at"] + 10800` | sai mốc 2 giờ | ti `test_no_offer_message_at_two_hours` |
| 18 | `renter_notify.py` | `status in ("open", "proposed")` | `status in ("open",)` | yêu cầu đã bắc cầu không bao giờ được báo | ti `test_no_offer_message_at_two_hours[after the bridge]` |
| 19 | `renter_notify.py` | `local.hour >= 22` | `(local.hour > 22) == True` | biên 22:00 | ti `test_22_sharp_waits_until_seven` |
| 20 | `renter_notify.py` | `local.hour < 7` | `local.hour <= 7` | biên 07:00 | ti `test_0659_still_quiet_and_seven_sharp_sends_once`, ti `test_a_message_is_due_at_the_moment_it_is_made_outside_quiet_hours` (7:30 phải đến hạn đúng lúc tạo, không lùi về 7:00) |
| 21 | `renter_notify.py` | `dt.datetime.fromtimestamp(now, VN)` | `dt.datetime.fromtimestamp(now, dt.timezone.utc)` | sai múi giờ | ti `test_22_sharp_waits_until_seven`, `test_last_second_before_22_goes_out` |
| 22 | `renter_notify.py` | `if quiet_due > now:` | `if quiet_due > now and row["kind"] != "notice:booked":` | tin "đã chốt" nửa đêm | ti `test_the_booked_message_to_the_renter_also_waits_for_seven` |
| 23 | `renter_notify.py` | `if status == "expired":` | `if (status in ("expired", "closed")) == True:` | báo hết hạn sai | ti `test_closing_it_yourself_sends_no_expired_message` |
| 24 | `renter_notify.py` | `if first and not has_shortlist and now >= first[0] + 86400:` | `if first and now >= first[0] + 86400:` | nhắc người đã chọn | ti `test_no_nudge_after_a_shortlist` |
| 25 | `renter_notify.py` | `AND status='pending'", (request["id"],)).fetchall()` | `AND status IN ('pending','booked') AND 1=1", (request["id"],)).fetchall()` | báo im lặng sai | ti `test_a_broker_who_booked_is_not_called_silent` |
| 26 | `renter_notify.py` | `slot_at>=? LIMIT 1` | `slot_at>? AND 1=1 LIMIT 1` | biên 4 giờ | ti `test_slots_gone_when_the_last_slot_is_under_four_hours` |
| 27 | `renter_notify.py` | `.fetchone()[0] + 1` | `.fetchone()[0] * 0 + 1` | khai giờ mới không được báo lại | ti `test_new_times_earn_a_new_slots_gone_message` |
| 28 | `db/renter.py` | `if not 7 <= vntime.from_ts(now).hour < 22:` | `if False == True:` | nhắc môi giới ban đêm | ti `test_broker_reminder_respects_quiet_hours` |
| 29 | `feat_renter_dispatch.py` | `webapp_url("/pick/" + request_id)` | `webapp_url("/xbroker/" + request_id)` | môi giới bị mở sai trang | sc `test_the_broker_message_opens_the_pick_screen_and_says_nothing_of_her` |

## Shortlist (mục 5)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 30 | `renter_offers.py` | `if any(key not in homes or homes[key][0]["banned"] for key in keys):` | `if (keys := [k for k in keys if k in homes]) and any(homes[key][0]["banned"] for key in keys):` | lưu một phần | sh `test_one_unknown_key_refuses_the_whole_list_and_keeps_the_old_one` |
| 31 | `renter_offers.py*` | lọc `kind='home'` | bỏ lọc kind | mã môi giới dùng như mã căn (KHÔNG ÁP DỤNG, đã xác minh 2/11: không còn bộ lọc `kind='home'` trong SQL; `save_shortlist` trong renter_offers.py dựng tập khoá từ chính các căn của yêu cầu này nên khoá lạ rơi ra 404 mà không có mệnh đề nào để tắt; hành vi do test bắt, kiểm tay) | sh `test_a_broker_key_is_not_a_home_key` |
| 32 | `renter_offers.py*` | lọc theo `request_id` | bỏ lọc | mã yêu cầu khác lọt vào (KHÔNG ÁP DỤNG, đã xác minh 2/11: không còn bộ lọc `request_id` riêng; tập khoá của `save_shortlist` chỉ gồm căn của yêu cầu này nên khoá của yêu cầu khác rơi ra 404 mà không có mệnh đề nào để tắt; hành vi do test bắt, kiểm tay) | sh `test_a_key_of_another_request_is_unknown_here` |
| 33 | `renter_offers.py` | `WHERE request_id=? AND status='booked')",` | `WHERE request_id=? AND status='nothing')",` | mất căn đã hẹn | sh `test_a_booked_brokers_home_cannot_be_dropped` |
| 34 | `renter_offers.py` | `return {"ok": True, "count": len(chosen)}, 200` | `return ({"ok": True, "count": len(chosen)}, 200) if not connect().execute("UPDATE renter_requests SET status='chosen' WHERE id=?", (row["id"],)).connection.commit() else None` | khoá sửa quá sớm | sh `test_the_request_can_still_be_edited_after_a_shortlist` |
| 35 | `renter_offers.py` | `not home["public"]["gone"] and reason is None` | `not home["public"]["gone"] and reason is None and not contacted` | không thêm căn được ở chosen | sh `test_selectable_stays_on_at_chosen`, sh `test_homes_of_a_contacted_broker_stay_selectable_at_chosen` |
| 36 | `feat_renter.py` | `if request.get("status") not in ("closed", "expired"):` | `if request.get("status") not in ("closed", "expired", "chosen"):` | khách mất đường vào màn so sánh | sh `test_the_bot_keeps_offers_and_hides_edit_at_chosen` |

## Khai giờ, liên hệ (mục 6)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 37 | `renter_schedule.py` | `MIN_NOTICE = 4 * 3600` | `MIN_NOTICE = 3 * 3600` | ô quá gần | sc `test_a_bad_send_changes_no_row[slot under four hours]`, `test_today_shows_only_what_is_four_hours_away` |
| 38 | `renter_schedule.py` | `for day in range(7) for hour in HOURS]` | `for day in range(8) for hour in HOURS]` | ô ngày thứ tám | sc `test_a_bad_send_changes_no_row[slot in the eighth day]` |
| 39 | `renter_schedule.py` | `if value not in allowed or value < _stamp(now) + MIN_NOTICE:` | `if (value not in allowed or value < _stamp(now) + MIN_NOTICE) and len(values) == 1:` | ô sai lọt vào | sc `test_a_bad_send_changes_no_row[one bad slot among good ones]` |
| 40 | `renter_schedule.py` | `conn.execute("DELETE FROM renter_availability WHERE request_id=?", (request_id,))` | `conn.execute("DELETE FROM renter_availability WHERE request_id=?", (request_id,)); conn.commit()` | lỗi giữa chừng để dở | sc `test_a_failure_half_way_leaves_nothing_behind`, sc `test_a_failed_second_send_keeps_the_old_hours` (lần gửi thứ hai mới có giờ cũ để xoá) |
| 41 | `renter_schedule.py` | `if existing:` | `if existing and conn.execute("DELETE FROM renter_contact_intents WHERE request_id=? AND broker_id=?", (request_id, broker_id)).rowcount < 0:` | môi giới cũ nhận lại, declined sống lại | sc `test_a_second_send_moves_the_hours_and_tells_nobody_old`, `test_a_declined_broker_is_not_asked_again` |
| 42 | `renter_schedule.py` | `sorted(set(slots + booked_slots))` | `sorted(set(slots))` | mất giờ đã hẹn | sc `test_a_booked_hour_survives_a_second_send` |
| 43 | `renter_schedule.py` | `locked = deals.has_unpaid_debt(broker_id, path=path) or (cooldown and float(cooldown) > now)` | `locked = False` | môi giới bị khoá vẫn nhận | sc `test_a_locked_broker_gets_no_intent_the_others_still_do` |
| 44 | `renter_rules.py` | `r"\+[0-9]{8,15}"` | `r"\+[0-9]{7,15}"` | nhận số 7 chữ số | sc `test_a_wrong_number_is_a_field_error[7 digits]` |
| 45 | `renter_rules.py` | `r"\+[0-9]{8,15}"` | `r"\+[0-9]{8,16}"` | nhận số 16 chữ số | sc `test_a_wrong_number_is_a_field_error[16 digits]` |
| 46 | `renter_rules.py` | `phones = normalize_phone(value)` | `phones = []` | số VN không chuẩn hoá | sc `test_every_vietnamese_form_is_stored_the_same_way` |
| 47 | `feat_renter.py` | `MessageHandler(filters.CONTACT, on_contact)` | `MessageHandler(filters.CONTACT & filters.COMMAND, on_contact)` | tin liên hệ bị nuốt | sc `test_the_contact_handler_comes_before_on_media` |
| 48 | `feat_renter.py` | `if not contact or not user or contact.user_id != user.id:` | `if not contact or not user or contact.user_id == -1:` | nhận số người khác | sc `test_a_contact_of_someone_else_is_refused` |
| 49 | `renter_schedule.py` | `shared["created_at"] < now - 3600` | `shared["created_at"] < now - 7200` | số quá hạn còn dùng | sc `test_the_shared_number_lasts_one_hour` |
| 50 | `renter_schedule.py` | `verified = int(bool(shared and shared["created_at"] >= now - 3600 and shared["phone"] == cleaned))` | `verified = 1` | xác thực giả | sc `test_a_typed_number_is_not_verified` |
| 51 | `renter_schedule.py` | `cleaned = renter_rules.clean_contact(channel, contact, username=username)` | `cleaned = str(contact or "").strip() or None` | hai luật cho hai đường | sc `test_web_and_bot_share_one_contact_rule` |
| 52 | `renter_schedule.py` | `"contact": _mask(request["phone"]) if request["availability_sent_at"] else None,` | `"contact": request["phone"] if request["availability_sent_at"] else None,` | lộ số trên màn | sc `test_after_sending_the_contact_is_masked`, pr `test_the_renter_screen_never_returns_her_full_contact` |

## Môi giới chốt, đua (mục 7)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 53 | `renter_schedule.py` | `clash = conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"` | `conn.commit(); clash = conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"` | hai người cùng thắng | pk `test_a_write_lock_held_while_both_arrive_still_gives_one_winner`, `test_two_brokers_same_hour_one_wins_the_other_learns_only_409`, pk `test_the_clash_check_and_the_booking_are_one_locked_step` (làm chậm câu UPDATE ngay sau kiểm trùng để hai luồng thật sự chồng nhau) |
| 54 | `renter_schedule.py` | `ABS(slot_at-?)<3600"` | `ABS(slot_at-?)<=3600"` | đúng 60 phút bị từ chối | pk `test_exactly_an_hour_apart_both_book`, `test_fifty_nine_minutes_apart_is_refused_sixty_is_allowed` |
| 55 | `renter_schedule.py` | `ABS(slot_at-?)<3600"` | `ABS(slot_at-?)<3500"` | 59 phút lọt qua | pk `test_fifty_nine_minutes_apart_is_refused_sixty_is_allowed` |
| 56 | `renter_schedule.py` | `phone = request["phone"] if request["contact_channel"] != "telegram" else ""` | `conn.commit(); phone = request["phone"] if request["contact_channel"] != "telegram" else ""` | giữ giờ mà không có lịch | pk `test_the_client_failing_returns_the_intent_and_leaks_nothing`, `test_the_viewing_failing_returns_the_intent_and_the_hour_is_open_again` |
| 57 | `renter_schedule.py` | `raise RuntimeError("viewing refused")` | `return {"error": "viewing refused " + str(request["name"]) + " " + str(request["phone"])}, 500` | lộ tên, số qua lỗi | pk cùng hai test trên (`_boom` mang tên + số) |
| 58 | `renter_schedule.py` | `else _find_client_by_phone(conn, broker_id, phone))` | `else None)` | khách trùng số không dùng lại | pk `test_a_client_with_the_same_number_is_reused`, `test_the_same_international_number_reuses_the_client` |
| 59 | `renter_schedule.py` | `phone = request["phone"] if request["contact_channel"] != "telegram" else ""` | `phone = request["phone"]` | số rác trong khách | pk `test_a_telegram_contact_goes_to_the_notes_with_no_phone` |
| 60 | `renter_schedule.py` | `scheduled_at=slot_at, max_listings=5, connection=conn)` | `scheduled_at=slot_at, connection=conn)` | buổi 5 căn hỏng | pk `test_a_visit_takes_five_homes` |
| 61 | `write_core.py` | `max_listings=VIEWING_MAX_LISTINGS, connection=None):` | `max_listings=5, connection=None):` | đổi hành vi lịch xem thường | pk `test_schedule_viewing_default_stays_three_and_five_needs_the_argument` |
| 62 | `renter_schedule.py` | `viewing_id = made["viewing_id"]` | `viewing_id = made["viewing_id"]; __import__("db.share", fromlist=["x"]).create_share_booking("mut-" + str(request_id), broker_id, request["name"], phone, listing_ids[0] if listing_ids else None)` | mở số lúc đặt | pk `test_no_share_booking_and_no_share_page` |

## Riêng tư D2 (mục 7)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 63 | `renter_schedule.py` | `"status": "closed" if closed else intent["status"]}` | `"status": "closed" if closed else intent["status"], "name": conn.execute("SELECT name FROM renter_requests WHERE id=?", (request_id,)).fetchone()[0]}` | lộ tên trước chốt | pr `test_the_view_scanned_whole_before_a_booking`, `test_no_field_of_the_view_is_about_a_person` |
| 64 | `renter_schedule.py` | `slots.append({"slot_at": value, "state": state})` | `slots.append({"slot_at": value, "state": state, "broker_id": broker_id})` | lộ ai chốt | pr `test_a_taken_hour_does_not_say_by_whom` |
| 65 | `renter_schedule.py` | `if not intent or not request:` | `if not request:` | lộ yêu cầu có tồn tại | pr `test_no_intent_looks_exactly_like_no_such_request` |
| 66 | `renter_schedule.py` | `WHERE s.request_id=? AND s.broker_id=?", (request_id, broker_id)):` | `WHERE s.request_id=? AND (s.broker_id=? OR 1=1)", (request_id, broker_id)):` | lộ căn môi giới khác | pr `test_the_view_does_not_count_other_brokers_or_show_their_homes` |
| 67 | `renter_schedule.py` | `payload = {"request_id": request_id, "listing_count": len(listing_ids)}` | `payload = {"request_id": request_id, "listing_count": len(listing_ids), "name": request["name"], "phone": request["phone"]}` | lộ qua hàng đợi | pr `test_the_ask_row_itself_holds_nothing_of_her` |
| 68 | `renter_offers.py` | `"key": broker["key"], "name": broker["name"], "initial": broker["name"][:1].upper(),` | `"key": broker["key"], "name": broker["name"], "initial": broker["name"][:1].upper(), "broker_phone": connect().execute("SELECT phone FROM brokers WHERE user_id=?", (broker["id"],)).fetchone()[0],` | khách thấy số trước chốt | pr `test_before_any_booking_the_renter_sees_no_broker_contact` |

## Sau chốt, kết thúc, khoá (mục 8, 9, 10)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 69 | `write_core.py` | `_renter_viewing_changed(viewing_id, v.get("scheduled_at"), cancelled=True,` | `(lambda *a, **k: None)(viewing_id, v.get("scheduled_at"), cancelled=True,` | đường web không báo khách | af `test_a_cancel_tells_the_renter_and_reopens_the_hour[web]` |
| 70 | `write_core.py` | `_renter_viewing_changed(viewing_id, new_time)` | `_unused = None` | đổi giờ không báo | af `test_a_move_tells_the_renter_and_keeps_the_booking` |
| 71 | `write_core.py` | `if outcome == "cancelled":` | `if outcome != "":` | `done` báo khách, intent đổi | af `test_a_viewing_closed_as_held_or_missed_changes_nothing_for_the_renter[done]` |
| 72 | `write_core.py` | `if v.get("status") == "scheduled" and v.get("scheduled_at") == new_time:` | `if v.get("status") == "scheduled" and v.get("scheduled_at") == new_time and False:` | đổi cùng giờ vẫn báo | af `test_a_move_to_the_same_time_tells_nobody` |
| 73 | `renter_schedule.py` | `" AND status='booked'", (request_id, broker_id)).fetchone()` | `" AND 1=1", (request_id, broker_id)).fetchone()` | huỷ lại lần hai một lịch đã huỷ (intent huỷ vẫn giữ viewing_id). Bản cũ (thêm `pending`) tương đương: intent chờ luôn có viewing_id NULL nên đã bị `not intent[0]` chặn | af `test_a_second_cancel_of_the_same_booking_is_refused_and_tells_nobody_again` |
| 74 | `renter_rules.py` | `AND viewing_id IS NOT NULL AND slot_at>?",` | `AND viewing_id IS NOT NULL AND slot_at>?-9999999999",` | huỷ cả hẹn đã qua | af `test_a_past_visit_is_not_cancelled_by_closing` |
| 75 | `db/match.py` | `AND client_id IS NOT NULL",` | `AND 1=0",` | môi giới đã chốt nhận tin không được chọn | af `test_the_not_chosen_message_waits_for_the_renter_then_skips_the_booked_broker_and_is_sent_once` |
| 76 | `db/renter.py` | `SELECT MAX(i.slot_at)+86400 FROM` | `SELECT MAX(i.slot_at)*0 FROM` | hết hạn khi còn hẹn | af `test_a_future_visit_holds_the_request_open_past_its_date` |
| 77 | `db/renter.py` | `SELECT MAX(i.slot_at)+86400 FROM` | `SELECT MAX(i.slot_at)+172800 FROM` | sai mốc | af `test_it_expires_one_day_after_the_last_visit_to_the_second` |
| 78 | `write_core.py` | `None if cancelled else scheduled_at` | `scheduled_at` | huỷ lịch mà intent vẫn giữ giờ (làm hẹn đã huỷ giữ yêu cầu). Bản cũ (thêm `cancelled` vào lọc hết hạn) tương đương: huỷ luôn xoá slot_at nên MAX bỏ qua nó | af `test_a_cancelled_visit_carries_no_hour`, `test_a_cancelled_visit_holds_nothing` |
| 79 | `db/renter_owner.py` | `WHERE i.request_id=renter_requests.id"` | `WHERE 1=0 AND i.request_id=renter_requests.id"` | match đóng trước làm mất số | af `test_the_match_closing_first_leaves_the_visit_and_the_number_alone` |
| 80 | `db/renter_owner.py` | `" WHERE id=? AND status IN ('open','proposed','chosen')"` | `" WHERE id=? AND status IN ('open','proposed')"` | chosen không bao giờ xong | af `test_the_match_closing_alone_ends_a_chosen_request_with_no_visit` (chỉ match đóng, ngày của khách chưa tới; hai test cũ bị `expire_requests` hết hạn trước nên không chạm dòng này), `test_sync_closed_then_finishes_it_after_the_visit` |
| 81 | `db/renter.py` | `SET status='expired', phone=NULL, contact_channel=NULL` | `SET status='expired', phone=NULL` | sót contact_channel | af `test_every_way_out_deletes_the_number_and_the_channel` |
| 82 | `db/renter.py` | `SET status=?,phone=NULL,contact_channel=NULL WHERE id=?",` | `SET status=?,phone=NULL WHERE id=?",` | sót kênh | af `test_every_way_out_deletes_the_number_and_the_channel[expired one]`, `test_every_way_out_deletes_the_number_and_the_channel[closed]` (dòng này là `_finish`, không phải `expire_requests`) |
| 83 | `renter_rules.py` | `"chosen" if state == "chosen" else` | `None if state == "chosen" else` | sửa được sau khi gửi | af `test_a_page_opened_before_sending_cannot_save_afterwards` |
| 84 | `db/renter_scan.py` | `if renter_request and renter_request.get("status") == "chosen":` | `if renter_request and renter_request.get("status") == "chosen" and False:` | phát lead mới sau khi gửi giờ | af `test_dispatch_finds_no_new_brokers_after_sending` |
| 85 | `renter_notify.py` | `if offers:` | `if offers and status in ("open", "proposed"):` | đề xuất muộn không báo | af `test_a_late_offer_still_earns_the_renter_a_message` |

## Giao diện (mục 5, 6, 7, 12)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 86 | `webapp/static/v2/pages-schedule.js` | `<main class="schedule-page" data-schedule-page` | `<main class="schedule-page" style="color:#fff" data-schedule-page` | màu cứng | ui `test_no_colour_code_outside_tokens` |
| 87 | `webapp/static/v2/pages-schedule.js` | `API.renterSchedule(ctx.params.id).then(` | `fetch('/api/renter/schedule/' + ctx.params.id).then(` | gọi thẳng | ui `test_the_page_never_calls_fetch_or_reads_telegram_directly` |
| 88 | `webapp/static/v2/platform.js` | `return since('6.9') && !!(t && t.requestContact);` | `return !!(t && t.requestContact);` | máy cũ lỗi | ui `test_the_share_button_goes_through_platform_with_a_version_check`, `test_an_old_telegram_has_no_share_button_and_typing_still_works` |
| 89 | `webapp/static/v2/pages-offers.js` | `selected[key] = !selected[key];` | `var nextState = !selected[key]; (data.brokers ? data.brokers : []).forEach(function (b) { if (b.home_keys.indexOf(key) >= 0) b.home_keys.forEach(function (k) { selected[k] = nextState; }); }); selected[key] = nextState;` | quay lại chọn theo môi giới | ui `test_homes_are_ticked_one_by_one_and_the_button_counts_homes` |
| 90 | `webapp/static/v2/pages-schedule.js` | `pressed: n === 0 ? 'false' : n === usable.length ? 'true' : 'mixed', usable: usable` | `pressed: n === 0 ? 'false' : 'true', usable: usable` | nút buổi sai | ui `test_one_hour_of_a_band_shows_part_of_it` |
| 91 | `webapp/static/v2/pages-schedule.js` | `if (error.status === 409) { picked = null; load(); }` | `if (error.status === 409) { App.refreshChrome(); }` | ô đã mất vẫn chọn được | ui `test_a_lost_race_reloads_the_hours_and_opens_nothing` |

## Luật chốt 13b (thêm sau vòng soi G12)
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 92 | `renter_offers.py` | `if any(count > 5 for count in counts.values()):` | `if any(count > 5 for count in counts.values()) and False:` | lưu 6 căn, viewing 5 căn lỗi | sh `test_more_than_five_homes_of_one_broker_refuse_the_whole_list` |
| 93 | `renter_offers.py` | `if any(count > 5 for count in counts.values()):` | `if any(count > 5 for count in counts.values()) and (connect().execute("DELETE FROM renter_shortlist WHERE request_id=?", (row["id"],)).connection.commit() is None):` | list cũ mất khi bị từ chối | sh `test_more_than_five_homes_of_one_broker_refuse_the_whole_list` (đòi `before` còn nguyên) |
| 94 | `renter_offers.py` | `count > 5 for count in counts.values()` | `count >= 5 for count in counts.values()` | từ chối nhầm đúng 5 căn | sh `test_five_homes_of_one_broker_are_accepted` |
| 95 | `renter_offers.py` | `if (not isinstance(keys, list) or len(keys) > 50` | `if (not isinstance(keys, list) or not keys or len(keys) > 50` | không bỏ chọn được | sh `test_an_empty_list_clears_the_shortlist` |
| 96 | `renter_offers.py` | `WHERE request_id=? AND status='booked')",` | `WHERE request_id=? AND status='booked' AND 1=0)",` | mất căn đã hẹn | sh `test_an_empty_list_clears_unbooked_homes_and_keeps_the_booked_brokers` |
| 97 | `renter_schedule.py` | `if not eligible:` | `if not eligible and False:` | khách `chosen` mà không ai nhận | sc `test_when_every_picked_broker_is_locked_nothing_changes_and_the_answer_says_no_broker` |
| 98 | `renter_schedule.py` | `if channel is None and contact is None and request["availability_sent_at"]:` | `if channel is None and contact is None and request["availability_sent_at"] and False:` | sửa giờ mất số | sc `test_a_second_send_without_a_contact_keeps_the_stored_one` |
| 99 | `renter_schedule.py` | `if channel is None and contact is None and request["availability_sent_at"]:` | `if request["availability_sent_at"]:` | đổi số không được | sc `test_a_second_send_with_a_contact_replaces_it` |
| 100 | `renter_schedule.py` | `cleaned = renter_rules.clean_contact(channel, contact, username=username)` | `cleaned = contact if request["availability_sent_at"] else renter_rules.clean_contact(channel, contact, username=username)` | số sai lọt vào lần gửi lại | sc `test_a_second_send_with_a_bad_contact_changes_nothing` |
| 101 | `renter_schedule.py` | `if not cleaned:` | `if not cleaned and request["availability_sent_at"]:` | khách chốt mà không có số | sc `test_a_first_send_without_a_contact_is_refused` |
| 102 | `renter_schedule.py` | `if str(row["phone"] or "").replace(" ", "") == phone.replace(" ", ""):` | `if str(row["phone"] or "").replace(" ", "") == phone.replace(" ", "") or row["id"] in [r[0] for r in conn.execute("SELECT id FROM clients WHERE broker_id=? AND name=(SELECT name FROM renter_requests WHERE phone=? LIMIT 1)", (broker_id, phone))]:` | gộp hai người trùng tên khác số | pk `test_two_renters_with_the_same_name_and_different_numbers_are_not_merged` |
| 103 | `renter_schedule.py` | `if str(row["phone"] or "").replace(" ", "") == phone.replace(" ", ""):` | `if str(row["phone"] or "").replace(" ", "") == "".join(c for c in phone if c.isdigit()):` | bỏ sót khách số quốc tế | pk `test_the_same_international_number_reuses_the_client` |
| 104 | `renter_schedule.py` | `if not phone:` | `if not phone and False:` | gộp vào khách cũ cùng tên | pk `test_a_contact_with_no_number_always_makes_a_new_client_even_for_a_known_name`, pk `test_a_contact_with_no_number_does_not_join_an_old_client_that_has_no_number_either` |
| 105 | `db/match.py` | `AND client_id IS NOT NULL",` | `AND status='booked'",` | môi giới bị huỷ hẹn nhận tin không được chọn | af `test_a_broker_whose_visit_was_cancelled_is_never_told_he_was_not_chosen` |
| 106 | `db/match.py` | `if current and current.get("status") == "chosen":` | `if current and current.get("status") == "chosen" and False:` | báo "không được chọn" khi khách còn đang hẹn | af `test_the_not_chosen_message_waits_for_the_renter_then_skips_the_booked_broker_and_is_sent_once` |
| 107 | `renter_schedule.py` | `if request["status"] != "chosen" or intent["status"] != "pending":` | `if request["status"] != "chosen" or intent["status"] != "pending" or conn.execute("SELECT 1 FROM match_requests WHERE status='closed' AND id IN (SELECT value FROM json_each(?))", (request["match_request_ids"] or "[]",)).fetchone():` | môi giới chậm mất hẹn | af `test_a_pending_broker_can_still_book_after_the_match_closed` |
| 108 | `renter_schedule.py` | `(request_id, broker_id, json.dumps(payload), now))` | `(request_id, broker_id, json.dumps(payload), now if 7 <= dt.datetime.fromtimestamp(now, VN).hour < 22 else now + 36000))` | ask bị hoãn đến 07:00 | ti `test_the_ask_to_a_broker_goes_out_at_night_and_is_stamped_when_made` |
| 109 | `renter_schedule.py` | `(request_id, broker_id, now, len(listing_ids), now, now))` | `(request_id, broker_id, now, len(listing_ids), None, now))` | mốc 24 giờ lệch | ti `test_the_ask_to_a_broker_goes_out_at_night_and_is_stamped_when_made`, `_asked` |
| 110 | `write_core.py` | `if outcome == "cancelled":` | `if outcome == "cancelled" or outcome == "no_show":` | no_show báo khách, intent đổi | af `test_a_viewing_closed_as_held_or_missed_changes_nothing_for_the_renter[no_show]` |
| 111 | `renter_offers.py` | `if item["status"] != "declined"}` | `if item["status"] == "booked"}` | cũ: chỉ đếm người đã chốt | sh `test_who_has_been_contacted_means_every_broker_who_has_not_declined` |
| 112 | `renter_offers.py` | `"contacted": sum(1 for broker in public_brokers if broker["contacted"])},` | `"contacted": sum(1 for broker in public_brokers if row.get("chosen_broker_id") == broker["key"])},` | tổng lệch | sh `test_who_has_been_contacted_means_every_broker_who_has_not_declined` |

## Hẹn lại và tin huỷ ban đêm (mục 13d, thêm 2/11)
Các test của nhóm này nằm trong `test_cb3_gate_r4.py`; runner chỉ biết tám tệp nên năm test được nhập lại ở cuối `test_cb3_after.py` để gọi bằng viết tắt `af`.
| # | Tệp | Chuỗi tìm | Chuỗi thay | Ý đột biến | Test bắt |
|---|---|---|---|---|---|
| 113 | `renter_schedule.py` | `"slot_at": intent["slot_at"]}), now))` | `"slot_at": intent["slot_at"]}), now)).connection.execute("UPDATE send_queue SET status='sent' WHERE kind='renter_viewing_cancelled' AND request_id=? AND broker_id=?", (request_id, broker_id))` | huỷ lần hai không đưa dòng cũ về queued | af `test_a_broker_is_asked_again_only_once` |
| 114 | `renter_schedule.py` | `int(existing["reopen_count"] or 0) < 1` | `int(existing["reopen_count"] or 0) < 2` | hỏi lại tới 2 lần thay vì 1 | af `test_a_broker_is_asked_again_only_once` |
| 115 | `write_core.py` | `notify=origin != "renter")` | `notify=True)` | đóng yêu cầu: khách vẫn nhận tin huỷ hẹn của chính mình | af `test_closing_the_request_tells_the_renter_nothing_about_her_own_visit_cancel` |
| 116 | `renter_schedule.py` | `client_id = (stored if stored and conn.execute(` | `client_id = (None if stored and conn.execute(` | chốt lại không dùng lại client_id, tạo khách trùng | af `test_booking_again_on_a_telegram_contact_makes_no_second_client` |
| 117 | `renter_schedule.py` | `_queue_notice(conn, request, "notice:booked", ref,` | `_queue_notice(conn, request, "notice:booked", str(broker_id),` | ref tin đã chốt không thêm số lần hẹn lại, khách không nhận tin lần hai | af `test_booking_the_same_broker_again_goes_the_whole_way` |
| 118 | `db/send_queue.py` | `if row["kind"] == "renter_viewing_nudge":` | `if row["kind"] == "renter_viewing_nudge" or row["kind"] == "renter_viewing_cancelled":` | tin huỷ tới môi giới bị dời qua đêm | af `test_a_night_renter_close_reaches_the_broker_at_once` |
