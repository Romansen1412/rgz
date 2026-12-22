# Модель состояний

| Код | Название | Описание |
|---|---|---|
| draft | Создан | Маркетолог заполнил данные макета. |
| designing | В разработке | Дизайнер создаёт или дорабатывает макет. |
| reviewing | На проверке | Юрист и бренд-менеджер независимо проверяют макет. |
| ready | Готов к утверждению | Обе проверки завершились успешно. |
| approved | Утверждён | Маркетолог утвердил макет. |
| rejected | Отклонён | Хотя бы одна проверка закончилась отказом. |
| expired | Закрыт по сроку | Истёк срок подготовки или утверждения. |

## Таблица переходов

| Текущее состояние | Действие | Роль | Условие | Новое состояние |
|---|---|---|---|---|
| draft | assign | marketer | — | designing |
| designing | submit | designer | Указана ссылка layout_url; результаты проверок сбрасываются | reviewing |
| designing | expire | system | Таймер 3 дня в BPMN | expired |
| reviewing | legal_review | lawyer | legal_result ещё не задан; передан result | reviewing |
| reviewing | brand_review | brand_manager | brand_result ещё не задан; передан result | reviewing |
| reviewing | evaluate | system | Обе проверки завершены; есть reject | rejected |
| reviewing | evaluate | system | Обе завершены; нет reject, есть revise | designing |
| reviewing | evaluate | system | Оба результата approved | ready |
| ready | approve | marketer | — | approved |
| ready | expire | system | Таймер 2 дня в BPMN | expired |

Все роли внутренние. При создании записывается действие create, исходное состояние NULL. При проверках статус не меняется: меняется соответствующее поле результата, затем система выполняет evaluate. При повторной отправке оба поля очищаются. Таймеры моделируются действиями system без проверки реального времени. Конечные состояния approved, rejected, expired не имеют действий.
