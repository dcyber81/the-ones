#!/usr/bin/env bash
# Bukti THE ONES — jalankan sendiri, lihat sendiri.
#   bash bukti.sh
# 1) Tes properti: 1.980 kasus acak ber-seed, invarian prinsip ditegakkan.
# 2) Self-hosting berlapis dua: THE ONES menjalankan THE ONES menjalankan
#    program — output harus sama persis dengan jalan langsung.
set -euo pipefail
cd "$(dirname "$0")"

echo "=== 1. Tes properti (invarian) ==="
python3 tests/test_properti.py

echo
echo "=== 2. Berdiri sendiri: THE ONES di atas THE ONES ==="
langsung="$(python3 theones.py examples/sapa.ones)"
berlapis="$(python3 theones.py selfhost/theones.ones selfhost/theones.ones examples/sapa.ones)"
echo "--- jalan langsung ---"
echo "$langsung"
echo "--- berlapis dua (THE ONES -> THE ONES -> sapa) ---"
echo "$berlapis"
# Normalisasi: sufiks hisab [timestamp #hash] hanya dicetak jalur
# langsung; isi program + catatan hisabnya yang harus sama persis.
norm() { sed -E 's/ \[[0-9T:+-]+ #[0-9a-f]+\]$//'; }
if [ "$(echo "$langsung" | norm)" = "$(echo "$berlapis" | norm)" ]; then
    echo "LOLOS — output sama persis (selain sufiks waktu/hash hisab). Bahasa ini menulis dirinya sendiri."
else
    echo "GAGAL — output berbeda."
    exit 1
fi

echo
echo "Semua bukti lolos. Rincian: docs/bukti.md"
