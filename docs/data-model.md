# Данные расчёта

Данные существуют в памяти на один вызов, БД и миграции этому компоненту не требуются. Правила — БП-2 и числовая часть БП-4. Даты прошлого проверяются будущим валидатором запроса, сам расчёт воспроизводим для любых календарных дат.

| Тип | Поля и ограничения |
|---|---|
| PricingRequest, неизменяемый dataclass | departure и return_date — строго datetime.date, datetime не допускается. Возврат позже вылета. travelers — int от 1 до 10. flight_rub и daily_rub — int ≥ 0. budget_rub — int > 0. bool, дроби, строки и None исключены. |
| PriceBreakdown, неизменяемый dataclass | days — положительный int. flights_rub = flight_rub × travelers. living_rub = daily_rub × days × travelers. total_rub = flights_rub + living_rub. within_budget — bool, total_rub ≤ budget_rub. |
| PricingError, ValueError | field — имя неверного поля, code — код из api.md. Сообщение содержит поле и код. |

PricingRequest представляет только расчётные параметры запроса. Каталог передаёт flight_rub и daily_rub из записи пары «город вылета — направление». Идентификатор направления и опубликованность остаются ответственностью каталога и подбора. Цена не зависит от месяца просмотра климата. Python int обеспечивает точное сложение и умножение без машинного переполнения.
