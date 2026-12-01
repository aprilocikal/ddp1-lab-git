# Package penanda untuk folder tests/.
# Tanpa file ini, `python -m unittest discover` tidak bisa menemukan tes
# karena folder tests/ bukan package Python.

import logging

# Saat tes berjalan, log INFO dari aplikasi dan httpx tidak perlu dicetak ke
# layar supaya hasil tes mudah dibaca. Ini hanya mengubah level logger, bukan
# mematikan logging, sehingga pemeriksaan log lewat self.assertLogs(...) tetap
# bekerja (assertLogs memasang level & handler-nya sendiri).
for _nama_logger in ("scele", "httpx", "httpx2"):
    logging.getLogger(_nama_logger).setLevel(logging.WARNING)
