Приложение для согласования рекламных макетов.

Создайте в папке проекта файл .env и задайте в нём пароль базы данных в виде POSTGRES_PASSWORD=ваш_пароль.

Чтобы запустить приложение, выполните docker compose up -d --build. Состояние контейнеров можно проверить командой docker compose ps -a.

Откройте http://localhost:8000/docs для работы с макетами. По адресу http://localhost:8000/health можно проверить связь с базой данных.

Для остановки выполните docker compose down. Данные останутся в томе PostgreSQL.

Диаграммы и таблица переходов лежат в папке docs.

![Проверки](https://github.com/Romansen1412/rgz/actions/workflows/pipeline.yml/badge.svg)

Измерение времени выполнения проверок pull request.
