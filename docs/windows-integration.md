# Integrated Windows development check / Интеграционная проверка Windows

The development workflow compiles both executable components, packages the actual desktop binary twice under synthetic version numbers 0.1.0 and 0.2.0, stages each package with the launcher, and runs its numerical and graphical diagnostics. It then rolls back, launches the previous version's numerical diagnostic, checks the saved synthetic project's bytes and rejects a deliberately corrupted executable.

The two packages contain the same binary: this verifies the update mechanics, not cross-version data migration. The tests run on GitHub's Windows runner, not a clean Windows 10 or 11 user machine. No public binary release, online updater, installer or publisher signing is provided by this workflow.

Русский: два EXE впервые проверяются вместе. Тестовые версии содержат один и тот же EXE приложения. Проекты хранятся отдельно, проверяется сохранность синтетического проекта. Это ещё не полноценный установщик, не сетевое обновление и не проверка совместимости разных форматов проектов.