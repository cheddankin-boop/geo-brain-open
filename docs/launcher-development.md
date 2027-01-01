# Development launcher / Загрузчик для разработки

The three independent Python release modules have been recovered from a local source checkpoint. They stage a trusted local ZIP, verify its inventory, switch the active version and allow an explicit rollback. The SHA-256 inventory is not publisher authentication. No real project data is included.

The Windows workflow builds only GeoBrainLauncher.exe and runs a subprocess smoke test using synthetic placeholder files. It does not publish an executable or build GeoBrainApp.exe. The smoke test never executes the placeholder application. It verifies staging two releases, checking the active release, rollback, preserving an unrelated project file, and rejecting a corrupted release.

Local check: `python smoke_launcher.py python gb_launcher.py`.

Русский: это промежуточный загрузчик, не готовая программа и не установщик. Сетевая проверка обновлений, подпись издателя, тесты Windows 10/11, реальная сборка геологического приложения и восстановление остальных научных модулей ещё не завершены. Публичный выпуск не производится.
