# Возможности токена GitHub (tools/.gh-token)

Проверено 31.12.2026 через GitHub API. Владелец: `kristallo1998-eng` (user id 335809654).
Сам токен в файл не записывается — хранится только в `tools/.gh-token` (в `.gitignore`).

## Права (scopes)
`admin:org, admin:org_hook, admin:repo_hook, project, repo, workflow, write:packages`

## Что может
- **Репозитории** (`repo`): полный доступ к публичным и приватным репозиториям аккаунта — чтение/запись кода, веток, тегов, коммитов, Issues/PR, релизов, файлов; создание и удаление репозиториев (кроме `delete_repo`, этой галочки нет).
- **GitHub Actions** (`workflow`): создание/изменение/удаление `.github/workflows/*.yml`, запуск и отмена workflow runs, управление секретами и переменными Actions (в `kristinayars` уже созданы секреты `CLOUDFLARE_API_KEY`, `CLOUDFLARE_EMAIL`).
- **Вебхуки** (`admin:repo_hook`, `admin:org_hook`): создание/изменение/удаление хуков репозиториев и организаций.
- **Организации** (`admin:org`): управление участниками, командами, проектами организации (организаций у аккаунта сейчас нет — `/user/orgs` пуст).
- **Проекты** (`project`): чтение/запись GitHub Projects.
- **Пакеты** (`write:packages`): публикация пакетов в GitHub Package Registry (без `delete:packages`).
- **GitHub Pages**: пуш в `gh-pages` обновляет зеркала (у репозиториев `kristallo1998-eng.github.io` и `kristinayars`).

## Доступ к проекту `kristallo1998-eng/kristinayars`
- Роль: **admin** (`admin/maintain/push/triage/pull` = true).
- Видимость: public, default branch: `gh-pages`; ветка `main` не защищена.
- Actions: включены, `allowed_actions: all`.
- Репозитории аккаунта: `kristinayars`, `kristallo1998-eng.github.io`, `kristinayars-preview`, `opencode`.

## Использование в проекте
- `tools/.gh-token` — деплой зеркал GitHub Pages (`tools/deploy_mirror.sh`, `deploy_github.sh`, `deploy_github_user.sh`).
- `git remote origin` — обновлён на этот токен для `git push`.
- Секреты Actions (`CLOUDFLARE_API_KEY`, `CLOUDFLARE_EMAIL`) позволяют `.github/workflows/deploy-cloudflare.yml` выкладывать сайт на Cloudflare Pages при каждом push в `main`.

## Ограничения / осторожно
- Нет `delete_repo`, `admin:enterprise`, `audit_log`, `billing` — удалить репозиторий этим токеном нельзя.
- Токен даёт полный доступ к репозиториям и Actions, поэтому не должен попадать в git или логи (файл в `.gitignore`).
