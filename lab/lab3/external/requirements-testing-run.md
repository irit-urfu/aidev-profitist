# Прогон чужого навыка: jdm4pku/RE-Skills → requirements-testing

Навык: https://github.com/jdm4pku/RE-Skills/tree/main/skills/requirements-testing — взят как есть, без доработок, подключён в Claude Code через `.claude/skills/requirements-testing`. Вход — тот же [docs/spec.md](../../../docs/spec.md) (версия 6). Ниже — результат навыка без правок, в его шаблоне (`template.md`) и на его языке.

---

# Requirements Test Cases: «Куда поехать» (КП)

**Version:** 0.1
**Date:** 2026-10-25
**Source Documents:** docs/spec.md v6

---

## Fit Criteria Review

| Requirement ID | Original Text | Problem | Fit Criterion Added |
|---|---|---|---|
| ФТ-42 | «…показывать изменения сразу» | "Immediately" is not measurable | "Changes are visible to all visitors within 5 seconds after save" |
| ФТ-13 | «…AI-подсказку для этого месяца…» | No time limit for the hint (only in НФТ-3 / ФТ-17) | Covered by ФТ-17 (15 s) and НФТ-3 (10 s, 90 %) — no change |
| НФТ-3 | «карточка отрисовывается до получения подсказки» | "Rendered" is not defined | "All card fields except the hint are visible (Largest Contentful Paint) before the hint request completes" |
| НФТ-5 | «все интерактивные элементы» | Set of interactive elements is not defined | "Every `button`, `a`, `input`, `select` and element with a click handler" |
| НФТ-1 | «ответ … приходит быстрее 1 с у 95 % запросов» | Errors are not considered: a fast 500 would pass | "p95 < 1 s **and** error rate < 1 %" |
| ФТ-8 | «бюджет не больше 0» | No upper bound for budget or trip length | "Budget ≤ 10 000 000 ₽; trip ≤ 60 days" |

---

## Test Cases from Functional Requirements

### Подбор (ФТ-1 — ФТ-10)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-1.1 | Positive | Published sea direction, flight 40 000 ₽, 5 000 ₽/day | Search 9 days, 2 travellers, budget 170 000 ₽, "sea" | Direction shown, cost 170 000 ₽ |
| TC-1.2 | Negative | Same | Budget 169 999 ₽ | Direction not shown |
| TC-1.3 | Boundary | Same | Type "любой" | Directions of all types within budget shown |
| TC-1.4 | Negative | Draft direction within budget | Search | Draft not shown |
| TC-2.1 | Positive | Direction without flight from Yekaterinburg | Search from Yekaterinburg | Direction not shown |
| TC-2.2 | Negative | Same direction has flight from Moscow | Search from Moscow | Direction shown |
| TC-3.1 | Positive | Directions with each visa mode | Search with "только без визы" | Only "не нужна" shown |
| TC-3.2 | Negative | Same | Flag off | All visa modes shown |
| TC-4.1 | Positive | Search form | Open city list | Exactly the 10 cities from the glossary |
| TC-4.2 | Negative | Search form | Type "Сочи" | No option |
| TC-5.1 | Positive | 3 results with different cost | No sort selected | Ascending cost |
| TC-5.2 | Boundary | 2 results with equal cost | Sort by cost | Alphabetical by city |
| TC-6.1 | Positive | Sea 27 °C, city 5 °C, mountains −15 °C in trip month | Sort by weather | Sea (1), city (17), mountains (33) |
| TC-6.2 | Boundary | Equal deviation | Sort by weather | Cheaper first, then alphabetical |
| TC-7.1 | Positive | 240, 260, 720 min | Sort by travel time | 240, 260, 720 |
| TC-7.2 | Boundary | Equal time | Sort by travel time | Cheaper first |
| TC-8.1 | Negative | Today 15.01 | Departure 14.01 | Rejected, error at departure field |
| TC-8.2 | Boundary | Today 15.01 | Departure 15.01 | Accepted |
| TC-8.3 | Boundary | — | Return = departure | Rejected |
| TC-8.4 | Boundary | — | Travellers 0 / 1 / 10 / 11 | 0 and 11 rejected; 1 and 10 accepted |
| TC-8.5 | Boundary | — | Budget 0 / 1 | 0 rejected; 1 accepted |
| TC-9.1 | Positive | No direction passes filters | Search | Exact text from ФТ-9 |
| TC-10.1 | Positive | Result 260 min, direct | Search | "4 ч 20 мин", "прямой рейс" |
| TC-10.2 | Boundary | 300 min / 45 min | Search | "5 ч" / "45 мин" |

### Карточка направления (ФТ-11 — ФТ-19)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-11.1 | Positive | Published direction with entry conditions | Open card | All ФТ-11 fields shown |
| TC-11.2 | Boundary | Entry conditions empty | Open card | No entry block |
| TC-12.1 | Positive | Opened from search, departure in July | Open card | July selected |
| TC-12.2 | Positive | Opened by link, today in January | Open card | January selected |
| TC-13.1 | Positive | Card open | Select July | July temperature, precipitation, hint with "Сгенерировано ИИ" |
| TC-14.1 | Positive | From search 2 travellers, 9 days | Open card | 80 000 + 90 000 = 170 000 ₽ |
| TC-14.2 | Negative | Same | Switch month | Calculation unchanged |
| TC-15.1 | Positive | Opened by link | Open card | Button "Посчитать в подборе", no calculation |
| TC-16.1 | Positive | Hint cached, nothing changed | Open card | No model call |
| TC-16.2 | Negative | Direction field changed | Open card | Model called |
| TC-16.3 | Negative | Flight changed | Open card | Model called |
| TC-17.1 | Negative | Model responds after 16 s | Open card | "Подсказка временно недоступна" |
| TC-17.2 | Boundary | Model responds after exactly 15.0 s | Open card | [REQUIREMENT GAP: GAP-5] |
| TC-18.1 | Negative | Model answer contains a price | Open card | Answer hidden, ФТ-17 text |
| TC-18.2 | Negative | Model answer contains another direction | Open card | Answer hidden |
| TC-18.3 | Boundary | Model answer contains a **draft** direction's city | Open card | [REQUIREMENT GAP: GAP-2] |
| TC-19.1 | Positive | Unpublished direction | Open card | Mark, description, approved reviews; no calculation, hint, favourite, form |
| TC-19.2 | Boundary | **Draft** direction opened by direct link | Open card | [REQUIREMENT GAP: GAP-10] |

### Аккаунты и избранное (ФТ-20 — ФТ-29)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-20.1 | Positive | New email | Register name 2–40, valid email, password 8–128 | Accepted |
| TC-20.2 | Boundary | — | Name 1 / 41, password 7 / 129 | Rejected with reason |
| TC-20.3 | Negative | Email exists in other case | Register | Rejected |
| TC-20.4 | Negative | — | Email without dot after "@" | Rejected |
| TC-21.1 | Positive | Registration accepted | — | One confirmation e-mail |
| TC-22.1 | Positive | Confirmed user | Correct credentials | Session opened |
| TC-22.2 | Negative | Confirmed user | Wrong password | "Неверный email или пароль" |
| TC-23.1 | Positive | Unconfirmed user | Correct credentials | "Подтвердите email" + resend button |
| TC-23.2 | Boundary | Unconfirmed user | Wrong password | [REQUIREMENT GAP: GAP-3] |
| TC-24.1 | Positive | Registered email | Request reset | Neutral text + e-mail |
| TC-24.2 | Negative | Unknown email | Request reset | Same text, no e-mail |
| TC-24.3 | Boundary | Reset link used once | Open link again | [REQUIREMENT GAP: GAP-6] |
| TC-25.1 | Positive | Logged in | "Выйти" | Session ended |
| TC-25.2 | Boundary | Logged in on two devices | "Выйти" on one | [REQUIREMENT GAP: GAP-9] |
| TC-26.1 | Positive | Logged in | "В избранное" | Saved |
| TC-26.2 | Boundary | Already in favourites | "В избранное" again | [REQUIREMENT GAP: GAP-4] |
| TC-27.1 | Positive | Favourites with published and unpublished | Open | Unpublished marked "Больше недоступно" |
| TC-27.2 | Boundary | Empty favourites | Open | [REQUIREMENT GAP: GAP-7] |
| TC-28.1 | Positive | Favourite exists | Remove | Removed |
| TC-29.1 | Positive | Guest | "В избранное" / "Оставить отзыв" | Login or registration offered |

### Отзывы (ФТ-30 — ФТ-34)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-30.1 | Positive | Logged in, no review | Rating 1–5, text 20–2000, 0–5 photos | Saved "на модерации" |
| TC-30.2 | Boundary | — | Text 19 / 2001, rating 0 / 6 | Rejected |
| TC-31.1 | Negative | — | GIF photo | Rejected with reason |
| TC-31.2 | Boundary | — | 10 485 760 / 10 485 761 bytes | Accepted / rejected |
| TC-31.3 | Boundary | 5 photos | 6th photo | Rejected |
| TC-32.1 | Negative | Review "на модерации" exists | Leave another | Not allowed |
| TC-32.2 | Positive | Only rejected review exists | Leave another | Allowed |
| TC-33.1 | Positive | Approved review | Any visitor opens card | Rating, text, photos, author name, date |
| TC-34.1 | Positive | Author with rejected review | Open card | Own review above others with reason |
| TC-34.2 | Negative | Other user | Open card | Rejected review not shown |

### Языки (ФТ-35 — ФТ-36)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-35.1 | Positive | First visit | Open site | Russian |
| TC-35.2 | Positive | — | Switch to English | Buttons, labels, errors, types, visa modes in English |
| TC-36.1 | Positive | English selected | Open card, receive e-mail | Content and e-mail in Russian |

### Администрирование (ФТ-37 — ФТ-48)

| Test ID | Type | Given | When | Then |
|---|---|---|---|---|
| TC-37.1 | Negative | User without role / guest | Open admin | 403 |
| TC-37.2 | Positive | Admin | Open admin | Opened |
| TC-38.1 | Positive | Admin | Open catalogue | All directions with statuses |
| TC-39.1 | Positive | Admin | Create direction | Status "черновик" |
| TC-40.1 | Negative | — | Missing required field / expense 0 / 0 or 11 photos | Not saved |
| TC-40.2 | Boundary | — | Entry conditions 500 / 501 | Saved / not saved |
| TC-40.3 | Boundary | — | Description of 100 000 characters | [REQUIREMENT GAP: GAP-11] |
| TC-41.1 | Positive | Admin | Add / change / delete flight | Saved |
| TC-41.2 | Negative | — | Price 0, time 0 | Not saved |
| TC-42.1 | Positive | Published direction | Edit and save | Still published, change visible within 5 s (fit criterion) |
| TC-43.1 | Positive | Draft, Open-Meteo up | Publish | Climate for 12 months saved |
| TC-44.1 | Negative | Open-Meteo down | Publish | Stays draft, message shown |
| TC-45.1 | Positive | Published with reviews and favourites | Unpublish | Removed from search; reviews and favourites kept |
| TC-46.1 | Positive | Reviews of all statuses | Open moderation | Default filter "на модерации" |
| TC-47.1 | Positive | Review "на модерации" | Approve | "одобрен" |
| TC-47.2 | Boundary | Review "отклонён" | Approve | [REQUIREMENT GAP: GAP-12] |
| TC-48.1 | Negative | — | Reject without reason / 301 chars | Not rejected |

---

## Test Cases from Quality Attributes

| Test ID | Requirement | Fit Criterion | Test |
|---|---|---|---|
| TC-Q1 | НФТ-1 | p95 < 1 s, error rate < 1 % | k6, 50 VU, 1 min ramp, 5 min steady, 200 directions |
| TC-Q2 | НФТ-2 | p95 < 1 s | Same k6 run, card endpoint |
| TC-Q3 | НФТ-3 | Card before hint; hint < 10 s in 90 % | 20 cold-cache opens |
| TC-Q4 | НФТ-4 | 0 prices, 0 other cities, ±1 °C | 20 random pairs, checklist |
| TC-Q5 | НФТ-5 | No horizontal scroll, targets ≥ 44×44 px | DevTools 360 px, 6 pages |
| TC-Q6 | НФТ-6 | Lighthouse ≥ 80 | 3 runs, median |
| TC-Q7 | НФТ-7 | Search and cards work | Block Open-Meteo |
| TC-Q8 | НФТ-8 | argon2id only | Inspect DB |
| TC-Q9 | НФТ-9 | 100 % keys translated | CI script |
| TC-Q10 | НФТ-10 | ≥ 99 % checks OK | /health every minute for a month |

---

## Requirements Gaps Found

| Gap ID | Source | Description | Suggested Resolution |
|---|---|---|---|
| GAP-1 | ФТ-42 | "Сразу" is not measurable | Changes visible within 5 s |
| GAP-2 | TC-18.3 | ФТ-18 "другие направления каталога" — does this include drafts and unpublished? | Only published directions |
| GAP-3 | TC-23.2 | Unconfirmed user with wrong password — which message? | Show "Неверный email или пароль" (do not reveal account state) |
| GAP-4 | TC-26.2 | Adding a direction already in favourites | Idempotent: no duplicate, no error |
| GAP-5 | TC-17.2 | Model answers in exactly 15.0 s | Treat ≥ 15.0 s as timeout |
| GAP-6 | TC-24.3 | Reset link reusable? | Single-use link |
| GAP-7 | TC-27.2 | Empty favourites — what text? | "В избранном пока ничего нет" |
| GAP-8 | НФТ-1 | Error rate not part of the criterion | Add "error rate < 1 %" |
| GAP-9 | TC-25.2 | Logout ends other sessions? | Only current session |
| GAP-10 | TC-19.2 | Draft opened by direct link (guest or user) | 404 for non-admins |
| GAP-11 | TC-40.3 | No limit on description length | 5 000 characters |
| GAP-12 | TC-47.2 | Can a rejected review be approved later? | Yes, admin can change status in any direction |

---

## Acceptance Test Summary

| Feature / UC | Total Tests | Critical | High | Medium | Low |
|---|---|---|---|---|---|
| Подбор | 24 | 10 | 8 | 6 | 0 |
| Карточка | 18 | 4 | 8 | 6 | 0 |
| Аккаунты и избранное | 20 | 8 | 6 | 4 | 2 |
| Отзывы | 10 | 0 | 6 | 4 | 0 |
| Языки | 3 | 0 | 0 | 3 | 0 |
| Администрирование | 17 | 6 | 7 | 4 | 0 |
| Quality attributes | 10 | 3 | 3 | 2 | 2 |
| **Total** | **102** | **31** | **38** | **29** | **4** |

### Validation checklist (Step 7)

- [x] Every requirement has at least one test case
- [x] Every test case has concrete expected results — except 10 marked as REQUIREMENT GAP
- [x] Boundary values are tested for all constrained inputs
- [x] Exception flows have corresponding test cases
- [x] Quality attributes have measurable fit criteria with corresponding tests
- [x] Requirements that cannot be tested are flagged (GAP-1 … GAP-12)
