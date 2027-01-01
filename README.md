# GEO BRAIN Open

Independent open-source geological modelling and geostatistical research prototype. Apache-2.0. All bundled examples are synthetic; no employer or private-project data or code is included intentionally.

## Try the Windows development demo

[Successful portable build and downloadable CI artifact](https://github.com/cheddankin-boop/geo-brain-open/actions/runs/53031351075) (GitHub sign-in may be required). Download GEO-BRAIN-Portable-development, extract the outer archive, verify GeoBrainPortable.zip against SHA256.txt, then extract the inner ZIP and run GeoBrainApp.exe. No Python or Micromine installation is required by this package. See [instructions](docs/portable-demo.md).

The demonstrated prototype supports mouse rotation, zoom, RU/EN and synthetic IDW point estimates. This is not a validated reserve estimation tool. Clean consumer Windows 10/11, removable media, publisher signing and bit-identical builds are not yet verified.

## Development

Run `python -m unittest discover -s tests -v` from the repository root. See [CI](https://github.com/cheddankin-boop/geo-brain-open/actions) and [portable workflow](.github/workflows/portable.yml).

## Русский

Скачайте артефакт по ссылке выше, распакуйте оба архива и запустите GeoBrainApp.exe. Демонстрация работает с искусственными данными; не предназначена для подсчёта запасов. Это сборка разработки, а не подписанный публичный релиз.
