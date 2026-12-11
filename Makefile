# Makefile THE ONES — jalan pintas tugas yang sudah ada di repo.
#   make tes         suite penuh (sama seperti CI .github/workflows/tes.yml)
#   make bukti       bash bukti.sh (invarian + self-host berlapis dua)
#   make format-cek  alat/format.py --cek atas semua berkas .ones
#   make benchmark   python3 alat/benchmark.py (angka terukur, lihat
#                    docs/performa.md; opsi: --ulang/--program/--jalur)
#   make bersih      buang cache & artefak kemasan (hisab.log TIDAK disentuh:
#                    itu catatan audit, bukan sampah)

PYTHON ?= python3

.PHONY: bantuan tes bukti format-cek benchmark bersih

bantuan:
	@echo "make tes | make bukti | make format-cek | make benchmark | make bersih"

tes:
	$(PYTHON) tests/run_tests.py
	@set -e; for berkas in tests/test_*.py; do \
		echo "== $$berkas"; \
		$(PYTHON) "$$berkas"; \
	done

bukti:
	bash bukti.sh

format-cek:
	@gagal=0; \
	for berkas in $$(find . -path ./.git -prune -o -name '*.ones' -print | sort); do \
		$(PYTHON) alat/format.py "$$berkas" --cek || gagal=1; \
	done; \
	if [ $$gagal -ne 0 ]; then \
		echo "format-cek: ada berkas belum rapi — rapikan dengan: $(PYTHON) alat/format.py <berkas> --tulis"; \
		exit 1; \
	fi; \
	echo "format-cek: semua berkas .ones sudah rapi"

benchmark:
	$(PYTHON) alat/benchmark.py

bersih:
	find . -type d -name __pycache__ -not -path './.git/*' -exec rm -rf {} + 2>/dev/null || true
	find . -name '*.pyc' -not -path './.git/*' -delete
	rm -rf build dist *.egg-info editor/vscode/*.vsix
	@echo "bersih: cache & artefak kemasan dibuang (hisab.log tidak disentuh)"
