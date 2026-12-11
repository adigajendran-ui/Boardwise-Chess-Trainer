# Third-party notices

Boardwise's application code is licensed under GNU GPL version 3 (GPL-3.0-only). Third-party dependencies retain their own copyrights and licenses.

| Component | Use | License / distribution note |
|---|---|---|
| [python-chess / chess](https://github.com/niklasf/python-chess) | The `chess==1.11.2` distribution provides chess rules, PGN, and UCI process integration | GPL-3.0-or-later. The combined application is distributed under GPL-3.0-only, which is one of the permitted versions. |
| [Stockfish](https://github.com/official-stockfish/Stockfish) | External UCI chess engine | GPL-3.0. **No Stockfish executable or source is bundled.** Install a platform-matched copy separately. If you redistribute Stockfish, comply with its GPL source and notice requirements. |
| [FastAPI](https://github.com/fastapi/fastapi) | HTTP API framework | MIT |
| [Uvicorn](https://github.com/encode/uvicorn) | ASGI server | BSD-3-Clause |
| [Pydantic](https://github.com/pydantic/pydantic) | Request validation | MIT |
| [NumPy](https://github.com/numpy/numpy) | ML feature arrays | BSD-3-Clause |
| [pandas](https://github.com/pandas-dev/pandas) | Dataset processing | BSD-3-Clause |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | Optional model training | BSD-3-Clause |
| [joblib](https://github.com/joblib/joblib) | Optional local model serialization | BSD-3-Clause |

This file is a practical inventory, not legal advice. Review the license terms and notices for the exact dependency versions you ship. Stockfish licensing information is maintained in its official repository; python-chess licensing information is maintained on the [chess PyPI project page](https://pypi.org/project/chess/).
