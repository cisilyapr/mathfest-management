"""
app_mathfest.py
Aplikasi Web Manajemen Lomba Mathfest / KOMET 2026
Menggunakan Flask, SQLite (mathfest_db.db), Tailwind CSS CDN, dan JavaScript Fetch API.

Jalankan dengan:
    py app_mathfest.py
"""

import sqlite3
from datetime import date

from flask import Flask, jsonify, render_template, request

from db_mathfest import DEFAULT_DB_PATH, get_connection, migrate_and_seed

app = Flask(__name__)
app.config["DATABASE"] = DEFAULT_DB_PATH
app.config["JSON_AS_ASCII"] = False


def db():
    return get_connection(app.config["DATABASE"])


def ok(data=None, message=None, status=200):
    payload = {"ok": True}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def fail(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def get_json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def parse_int(val, default=None):
    if val is None or str(val).strip() == "":
        return default
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def parse_float(val, default=None):
    if val is None or str(val).strip() == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def clean_str(val):
    if val is None:
        return ""
    return str(val).strip()


def translate_integrity_error(err):
    msg = str(err)
    low = msg.lower()
    if "foreign key constraint failed" in low:
        return (
            "Data tidak dapat dihapus atau disimpan karena masih terhubung dengan data lain "
            "(atau referensi ID yang dipilih tidak valid)."
        )
    if "unique constraint failed" in low:
        field = msg.split(":")[-1].strip() if ":" in msg else "field unik"
        return f"Data duplikat terdeteksi pada kolom ({field}). Gunakan nilai yang berbeda."
    if "check constraint failed" in low:
        return "Nilai yang dimasukkan tidak memenuhi aturan validasi database."
    return f"Pelanggaran integritas database: {msg}"


# ---------------------------------------------------------------------------
# Perhitungan Hasil Lomba (Dipakai oleh Dashboard, Hasil Lomba, dan Arsip)
# ---------------------------------------------------------------------------

def compute_hasil_lomba(conn, id_lomba=None, id_periode=None):
    """
    Hitung total nilai mentah, rata-rata nilai berbobot (skala 0-100),
    total penalti tim dari tabel penalti_peserta, nilai akhir,
    peringkat, dan status pemenang per lomba.
    """
    params = []
    where = ["1=1"]
    if id_lomba is not None:
        where.append("l.id_lomba = ?")
        params.append(id_lomba)
    if id_periode is not None:
        where.append("l.id_periode = ?")
        params.append(id_periode)

    lomba_rows = conn.execute(
        f"""
        SELECT l.id_lomba, l.kode_lomba, l.nama_lomba, l.jenjang,
               p.id_periode, p.kode_periode, p.nama_periode, p.tahun, p.status AS status_periode
        FROM lomba l
        JOIN periode_mathfest p ON l.id_periode = p.id_periode
        WHERE {' AND '.join(where)}
        ORDER BY p.tahun DESC, l.id_lomba ASC
        """,
        params,
    ).fetchall()

    results = []
    for lmb in lomba_rows:
        lid = lmb["id_lomba"]
        kriteria_rows = conn.execute(
            """
            SELECT id_kriteria, kode_kriteria, nama_kriteria, bobot, nilai_maks
            FROM kriteria_penilaian
            WHERE id_lomba = ?
            ORDER BY kode_kriteria
            """,
            (lid,),
        ).fetchall()
        kriteria_map = {k["id_kriteria"]: dict(k) for k in kriteria_rows}
        total_bobot = sum(k["bobot"] for k in kriteria_rows)

        juri_count = conn.execute(
            "SELECT COUNT(*) AS c FROM juri WHERE id_lomba = ?", (lid,)
        ).fetchone()["c"]

        team_rows = conn.execute(
            """
            SELECT kp.id_kelompok, kp.nama_kelompok, kp.nama_sekolah, kp.grup_id,
                   COALESCE(pd.status_pendaftaran, 'Belum Terdaftar') AS status_pendaftaran,
                   (SELECT COUNT(*) FROM peserta_komet pk WHERE pk.id_kelompok = kp.id_kelompok) AS jumlah_anggota
            FROM kelompok_peserta kp
            LEFT JOIN pendaftaran pd
              ON pd.id_kelompok = kp.id_kelompok AND pd.id_lomba = kp.id_lomba
            WHERE kp.id_lomba = ?
            ORDER BY kp.id_kelompok
            """,
            (lid,),
        ).fetchall()

        # Ambil total penalti per kelompok pada lomba ini
        penalti_rows = conn.execute(
            """
            SELECT pk.id_kelompok, COALESCE(SUM(pp.poin_penalti), 0) AS total_penalti,
                   COUNT(pp.id_penalti) AS jumlah_pelanggaran
            FROM penalti_peserta pp
            JOIN pembagian_ruangan pr ON pp.id_pembagian = pr.id_pembagian
            JOIN nomor_peserta np ON pr.id_nomor = np.id_nomor
            JOIN peserta_komet pk ON np.id_peserta = pk.id_peserta
            WHERE np.id_lomba = ?
            GROUP BY pk.id_kelompok
            """,
            (lid,),
        ).fetchall()
        penalti_map = {
            r["id_kelompok"]: (r["total_penalti"], r["jumlah_pelanggaran"])
            for r in penalti_rows
        }

        # Ambil seluruh entri penilaian untuk lomba ini
        score_rows = conn.execute(
            """
            SELECT id_kelompok, id_juri, id_kriteria, nilai
            FROM penilaian
            WHERE id_lomba = ?
            """,
            (lid,),
        ).fetchall()

        # Kelompokkan nilai per tim -> per kriteria
        scores_by_team = {}
        for sr in score_rows:
            scores_by_team.setdefault(sr["id_kelompok"], []).append(sr)

        ranking = []
        for team in team_rows:
            tid = team["id_kelompok"]
            t_scores = scores_by_team.get(tid, [])
            total_mentah = round(sum(s["nilai"] for s in t_scores), 2)
            jml_entri = len(t_scores)
            rata_mentah = round(total_mentah / jml_entri, 2) if jml_entri else 0.0

            # Hitung rata-rata berbobot berdasarkan kriteria
            by_kriteria = {}
            for s in t_scores:
                by_kriteria.setdefault(s["id_kriteria"], []).append(s["nilai"])

            detail_kriteria = []
            nilai_berbobot = 0.0
            for kid, kinfo in kriteria_map.items():
                vals = by_kriteria.get(kid, [])
                avg_k = (sum(vals) / len(vals)) if vals else 0.0
                norm_k = (avg_k / kinfo["nilai_maks"]) * kinfo["bobot"] if kinfo["nilai_maks"] > 0 else 0.0
                nilai_berbobot += norm_k
                detail_kriteria.append(
                    {
                        "id_kriteria": kid,
                        "nama_kriteria": kinfo["nama_kriteria"],
                        "bobot": kinfo["bobot"],
                        "rata_rata": round(avg_k, 2),
                        "kontribusi": round(norm_k, 2),
                    }
                )

            if total_bobot > 0 and total_bobot != 100 and jml_entri > 0:
                skala_100 = (nilai_berbobot / total_bobot) * 100.0
            else:
                skala_100 = nilai_berbobot

            skala_100 = round(skala_100, 2)
            total_penalti, jml_pelanggaran = penalti_map.get(tid, (0, 0))
            nilai_akhir = round(skala_100 + total_penalti, 2) if jml_entri else 0.0

            ranking.append(
                {
                    "id_kelompok": tid,
                    "nama_kelompok": team["nama_kelompok"],
                    "nama_sekolah": team["nama_sekolah"],
                    "grup_id": team["grup_id"],
                    "jumlah_anggota": team["jumlah_anggota"],
                    "status_pendaftaran": team["status_pendaftaran"],
                    "jumlah_nilai_masuk": jml_entri,
                    "total_nilai_mentah": total_mentah,
                    "rata_rata_mentah": rata_mentah,
                    "nilai_berbobot": skala_100,
                    "total_penalti": total_penalti,
                    "jumlah_pelanggaran": jml_pelanggaran,
                    "nilai_akhir": nilai_akhir,
                    "sudah_dinilai": jml_entri > 0,
                    "detail_kriteria": detail_kriteria,
                }
            )

        # Urutkan yang sudah dinilai lebih dulu berdasarkan nilai_akhir DESC
        ranking.sort(
            key=lambda x: (
                0 if x["sudah_dinilai"] else 1,
                -x["nilai_akhir"],
                -x["nilai_berbobot"],
                -x["total_nilai_mentah"],
                x["nama_kelompok"].lower(),
            )
        )

        # Tentukan peringkat (tie-aware) dan label pemenang
        rank_counter = 0
        prev_key = None
        for idx, item in enumerate(ranking, start=1):
            if not item["sudah_dinilai"]:
                item["peringkat"] = None
                item["status_pemenang"] = "Belum Dinilai"
                continue
            cur_key = (item["nilai_akhir"], item["nilai_berbobot"])
            if cur_key != prev_key:
                rank_counter = idx
                prev_key = cur_key
            item["peringkat"] = rank_counter
            if rank_counter == 1:
                item["status_pemenang"] = "Juara 1"
            elif rank_counter == 2:
                item["status_pemenang"] = "Juara 2"
            elif rank_counter == 3:
                item["status_pemenang"] = "Juara 3"
            else:
                item["status_pemenang"] = "Peserta / Finalis"

        results.append(
            {
                "id_lomba": lid,
                "kode_lomba": lmb["kode_lomba"],
                "nama_lomba": lmb["nama_lomba"],
                "jenjang": lmb["jenjang"],
                "id_periode": lmb["id_periode"],
                "kode_periode": lmb["kode_periode"],
                "nama_periode": lmb["nama_periode"],
                "tahun": lmb["tahun"],
                "status_periode": lmb["status_periode"],
                "total_bobot": round(total_bobot, 2),
                "jumlah_juri": juri_count,
                "jumlah_kriteria": len(kriteria_rows),
                "jumlah_tim": len(ranking),
                "peringkat": ranking,
            }
        )

    return results


# ---------------------------------------------------------------------------
# Halaman Utama (SPA)
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Dropdown Options & Dashboard
# ---------------------------------------------------------------------------

@app.route("/api/options")
def api_options():
    id_periode = parse_int(request.args.get("id_periode"))
    id_lomba = parse_int(request.args.get("id_lomba"))
    conn = db()
    try:
        periodes = [
            dict(r)
            for r in conn.execute(
                "SELECT id_periode, kode_periode, nama_periode, tahun, status FROM periode_mathfest ORDER BY tahun DESC, id_periode DESC"
            ).fetchall()
        ]

        if id_periode:
            lombas = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.id_lomba, l.id_periode, l.kode_lomba, l.nama_lomba, l.jenjang, p.tahun, p.nama_periode
                    FROM lomba l
                    JOIN periode_mathfest p ON l.id_periode = p.id_periode
                    WHERE l.id_periode = ?
                    ORDER BY l.id_lomba
                    """,
                    (id_periode,),
                ).fetchall()
            ]
        else:
            lombas = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.id_lomba, l.id_periode, l.kode_lomba, l.nama_lomba, l.jenjang, p.tahun, p.nama_periode
                    FROM lomba l
                    JOIN periode_mathfest p ON l.id_periode = p.id_periode
                    ORDER BY p.tahun DESC, l.id_lomba
                    """
                ).fetchall()
            ]

        def fetch_by_lomba(sql_all, sql_one):
            rows = conn.execute(sql_one, (id_lomba,)).fetchall() if id_lomba else conn.execute(sql_all).fetchall()
            return [dict(r) for r in rows]

        tim = fetch_by_lomba(
            """
            SELECT kp.id_kelompok, kp.id_lomba, kp.nama_kelompok, kp.nama_sekolah, kp.grup_id, l.kode_lomba, p.tahun
            FROM kelompok_peserta kp
            JOIN lomba l ON kp.id_lomba = l.id_lomba
            JOIN periode_mathfest p ON l.id_periode = p.id_periode
            ORDER BY p.tahun DESC, kp.nama_kelompok
            """,
            """
            SELECT kp.id_kelompok, kp.id_lomba, kp.nama_kelompok, kp.nama_sekolah, kp.grup_id, l.kode_lomba, p.tahun
            FROM kelompok_peserta kp
            JOIN lomba l ON kp.id_lomba = l.id_lomba
            JOIN periode_mathfest p ON l.id_periode = p.id_periode
            WHERE kp.id_lomba = ?
            ORDER BY kp.nama_kelompok
            """,
        )

        ruangan = fetch_by_lomba(
            """
            SELECT r.id_ruangan, r.id_lomba, r.kode_ruangan, r.nama_ruangan, r.kapasitas, l.kode_lomba
            FROM ruangan r
            JOIN lomba l ON r.id_lomba = l.id_lomba
            ORDER BY r.kode_ruangan
            """,
            """
            SELECT r.id_ruangan, r.id_lomba, r.kode_ruangan, r.nama_ruangan, r.kapasitas, l.kode_lomba
            FROM ruangan r
            JOIN lomba l ON r.id_lomba = l.id_lomba
            WHERE r.id_lomba = ?
            ORDER BY r.kode_ruangan
            """,
        )

        juri = fetch_by_lomba(
            """
            SELECT j.id_juri, j.id_lomba, j.kode_juri, j.nama_juri, j.instansi, l.kode_lomba
            FROM juri j
            JOIN lomba l ON j.id_lomba = l.id_lomba
            ORDER BY j.kode_juri
            """,
            """
            SELECT j.id_juri, j.id_lomba, j.kode_juri, j.nama_juri, j.instansi, l.kode_lomba
            FROM juri j
            JOIN lomba l ON j.id_lomba = l.id_lomba
            WHERE j.id_lomba = ?
            ORDER BY j.kode_juri
            """,
        )

        kriteria = fetch_by_lomba(
            """
            SELECT k.id_kriteria, k.id_lomba, k.kode_kriteria, k.nama_kriteria, k.bobot, k.nilai_maks, l.kode_lomba
            FROM kriteria_penilaian k
            JOIN lomba l ON k.id_lomba = l.id_lomba
            ORDER BY k.kode_kriteria
            """,
            """
            SELECT k.id_kriteria, k.id_lomba, k.kode_kriteria, k.nama_kriteria, k.bobot, k.nilai_maks, l.kode_lomba
            FROM kriteria_penilaian k
            JOIN lomba l ON k.id_lomba = l.id_lomba
            WHERE k.id_lomba = ?
            ORDER BY k.kode_kriteria
            """,
        )

        return ok(
            {
                "periode": periodes,
                "lomba": lombas,
                "tim": tim,
                "ruangan": ruangan,
                "juri": juri,
                "kriteria": kriteria,
            }
        )
    finally:
        conn.close()


@app.route("/api/dashboard")
def api_dashboard():
    id_periode = parse_int(request.args.get("id_periode"))
    conn = db()
    try:
        # Statistik keseluruhan
        totals = {
            "periode": conn.execute("SELECT COUNT(*) FROM periode_mathfest").fetchone()[0],
            "lomba": conn.execute("SELECT COUNT(*) FROM lomba").fetchone()[0],
            "tim": conn.execute("SELECT COUNT(*) FROM kelompok_peserta").fetchone()[0],
            "peserta": conn.execute("SELECT COUNT(*) FROM peserta_komet").fetchone()[0],
            "pendaftaran": conn.execute("SELECT COUNT(*) FROM pendaftaran").fetchone()[0],
            "juri": conn.execute("SELECT COUNT(*) FROM juri").fetchone()[0],
            "jadwal": conn.execute("SELECT COUNT(*) FROM jadwal").fetchone()[0],
            "penilaian": conn.execute("SELECT COUNT(*) FROM penilaian").fetchone()[0],
        }

        # Jika tidak dipilih, gunakan periode aktif terbaru
        if id_periode:
            active_periode = conn.execute(
                "SELECT * FROM periode_mathfest WHERE id_periode = ?", (id_periode,)
            ).fetchone()
        else:
            active_periode = conn.execute(
                """
                SELECT * FROM periode_mathfest
                ORDER BY CASE WHEN status = 'Aktif' THEN 0 ELSE 1 END, tahun DESC, id_periode DESC
                LIMIT 1
                """
            ).fetchone()

        periode_stats = {}
        hasil_ringkas = []
        jadwal_terdekat = []

        if active_periode:
            pid = active_periode["id_periode"]
            periode_stats = {
                "lomba": conn.execute("SELECT COUNT(*) FROM lomba WHERE id_periode = ?", (pid,)).fetchone()[0],
                "tim": conn.execute(
                    "SELECT COUNT(*) FROM kelompok_peserta kp JOIN lomba l ON kp.id_lomba = l.id_lomba WHERE l.id_periode = ?",
                    (pid,),
                ).fetchone()[0],
                "peserta": conn.execute(
                    """
                    SELECT COUNT(*) FROM peserta_komet pk
                    JOIN kelompok_peserta kp ON pk.id_kelompok = kp.id_kelompok
                    JOIN lomba l ON kp.id_lomba = l.id_lomba
                    WHERE l.id_periode = ?
                    """,
                    (pid,),
                ).fetchone()[0],
                "terverifikasi": conn.execute(
                    """
                    SELECT COUNT(*) FROM pendaftaran pd
                    JOIN lomba l ON pd.id_lomba = l.id_lomba
                    WHERE l.id_periode = ? AND pd.status_pendaftaran = 'Terverifikasi'
                    """,
                    (pid,),
                ).fetchone()[0],
                "hadir": conn.execute(
                    """
                    SELECT COUNT(*) FROM kehadiran_peserta kh
                    JOIN pembagian_ruangan pr ON kh.id_pembagian = pr.id_pembagian
                    JOIN nomor_peserta np ON pr.id_nomor = np.id_nomor
                    JOIN lomba l ON np.id_lomba = l.id_lomba
                    WHERE l.id_periode = ? AND kh.status_kehadiran = 'Hadir'
                    """,
                    (pid,),
                ).fetchone()[0],
                "penalti_count": conn.execute(
                    """
                    SELECT COUNT(*) FROM penalti_peserta pp
                    JOIN pembagian_ruangan pr ON pp.id_pembagian = pr.id_pembagian
                    JOIN nomor_peserta np ON pr.id_nomor = np.id_nomor
                    JOIN lomba l ON np.id_lomba = l.id_lomba
                    WHERE l.id_periode = ?
                    """,
                    (pid,),
                ).fetchone()[0],
            }

            hasil_ringkas = compute_hasil_lomba(conn, id_periode=pid)
            jadwal_terdekat = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT j.id_jadwal, j.nama_kegiatan, j.tanggal, j.waktu_mulai, j.waktu_selesai,
                           j.lokasi, l.kode_lomba
                    FROM jadwal j
                    JOIN lomba l ON j.id_lomba = l.id_lomba
                    WHERE l.id_periode = ?
                    ORDER BY j.tanggal ASC, j.waktu_mulai ASC
                    LIMIT 5
                    """,
                    (pid,),
                ).fetchall()
            ]

        return ok(
            {
                "totals": totals,
                "active_periode": dict(active_periode) if active_periode else None,
                "periode_stats": periode_stats,
                "hasil_lomba": hasil_ringkas,
                "jadwal": jadwal_terdekat,
            }
        )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. CRUD Periode Mathfest
# ---------------------------------------------------------------------------

@app.route("/api/periode", methods=["GET", "POST"])
def api_periode():
    conn = db()
    try:
        if request.method == "GET":
            rows = conn.execute(
                """
                SELECT p.*,
                       (SELECT COUNT(*) FROM lomba l WHERE l.id_periode = p.id_periode) AS jumlah_lomba,
                       (SELECT COUNT(*) FROM kelompok_peserta kp JOIN lomba l ON kp.id_lomba = l.id_lomba WHERE l.id_periode = p.id_periode) AS jumlah_tim
                FROM periode_mathfest p
                ORDER BY p.tahun DESC, p.id_periode DESC
                """
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        kode = clean_str(b.get("kode_periode"))
        nama = clean_str(b.get("nama_periode"))
        tahun = parse_int(b.get("tahun"))
        tgl_mulai = clean_str(b.get("tanggal_mulai"))
        tgl_selesai = clean_str(b.get("tanggal_selesai"))
        status = clean_str(b.get("status")) or "Aktif"

        if not (kode and nama and tahun and tgl_mulai and tgl_selesai):
            return fail("Kode, nama periode, tahun, tanggal mulai, dan tanggal selesai wajib diisi.")
        if tgl_selesai < tgl_mulai:
            return fail("Tanggal selesai tidak boleh lebih awal dari tanggal mulai.")

        cur = conn.execute(
            """
            INSERT INTO periode_mathfest
                (kode_periode, nama_periode, tahun, tanggal_mulai, tanggal_selesai, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (kode, nama, tahun, tgl_mulai, tgl_selesai, status),
        )
        conn.commit()
        return ok({"id_periode": cur.lastrowid}, f"Periode \"{nama}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/periode/<int:item_id>", methods=["PUT", "DELETE"])
def api_periode_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_periode, nama_periode FROM periode_mathfest WHERE id_periode = ?",
            (item_id,),
        ).fetchone()
        if not exists:
            return fail("Periode tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM periode_mathfest WHERE id_periode = ?", (item_id,))
            conn.commit()
            return ok(message=f"Periode \"{exists['nama_periode']}\" berhasil dihapus.")

        b = get_json_body()
        kode = clean_str(b.get("kode_periode"))
        nama = clean_str(b.get("nama_periode"))
        tahun = parse_int(b.get("tahun"))
        tgl_mulai = clean_str(b.get("tanggal_mulai"))
        tgl_selesai = clean_str(b.get("tanggal_selesai"))
        status = clean_str(b.get("status")) or "Aktif"

        if not (kode and nama and tahun and tgl_mulai and tgl_selesai):
            return fail("Semua kolom periode wajib diisi.")
        if tgl_selesai < tgl_mulai:
            return fail("Tanggal selesai tidak boleh lebih awal dari tanggal mulai.")

        conn.execute(
            """
            UPDATE periode_mathfest
            SET kode_periode = ?, nama_periode = ?, tahun = ?,
                tanggal_mulai = ?, tanggal_selesai = ?, status = ?
            WHERE id_periode = ?
            """,
            (kode, nama, tahun, tgl_mulai, tgl_selesai, status, item_id),
        )
        conn.commit()
        return ok(message=f"Periode \"{nama}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 2. CRUD Data Lomba KOMET
# ---------------------------------------------------------------------------

@app.route("/api/lomba", methods=["GET", "POST"])
def api_lomba():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            params = []
            where = ""
            if id_periode:
                where = "WHERE l.id_periode = ?"
                params.append(id_periode)
            rows = conn.execute(
                f"""
                SELECT l.*, p.nama_periode, p.tahun, p.kode_periode,
                       (SELECT COUNT(*) FROM kelompok_peserta kp WHERE kp.id_lomba = l.id_lomba) AS jumlah_tim,
                       (SELECT COUNT(*) FROM juri j WHERE j.id_lomba = l.id_lomba) AS jumlah_juri
                FROM lomba l
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                {where}
                ORDER BY p.tahun DESC, l.id_lomba ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_periode = parse_int(b.get("id_periode"))
        kode = clean_str(b.get("kode_lomba"))
        nama = clean_str(b.get("nama_lomba"))
        jenjang = clean_str(b.get("jenjang"))
        deskripsi = clean_str(b.get("deskripsi"))

        if not (id_periode and kode and nama and jenjang):
            return fail("Periode, kode lomba, nama lomba, dan jenjang wajib diisi.")

        cur = conn.execute(
            """
            INSERT INTO lomba (id_periode, kode_lomba, nama_lomba, jenjang, deskripsi)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_periode, kode, nama, jenjang, deskripsi),
        )
        conn.commit()
        return ok({"id_lomba": cur.lastrowid}, f"Lomba \"{nama}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/lomba/<int:item_id>", methods=["PUT", "DELETE"])
def api_lomba_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_lomba, nama_lomba FROM lomba WHERE id_lomba = ?", (item_id,)
        ).fetchone()
        if not exists:
            return fail("Data lomba tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM lomba WHERE id_lomba = ?", (item_id,))
            conn.commit()
            return ok(message=f"Lomba \"{exists['nama_lomba']}\" berhasil dihapus.")

        b = get_json_body()
        id_periode = parse_int(b.get("id_periode"))
        kode = clean_str(b.get("kode_lomba"))
        nama = clean_str(b.get("nama_lomba"))
        jenjang = clean_str(b.get("jenjang"))
        deskripsi = clean_str(b.get("deskripsi"))

        if not (id_periode and kode and nama and jenjang):
            return fail("Periode, kode lomba, nama lomba, dan jenjang wajib diisi.")

        conn.execute(
            """
            UPDATE lomba
            SET id_periode = ?, kode_lomba = ?, nama_lomba = ?, jenjang = ?, deskripsi = ?
            WHERE id_lomba = ?
            """,
            (id_periode, kode, nama, jenjang, deskripsi, item_id),
        )
        conn.commit()
        return ok(message=f"Lomba \"{nama}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 3. CRUD Data Tim (kelompok_peserta)
# ---------------------------------------------------------------------------

@app.route("/api/tim", methods=["GET", "POST"])
def api_tim():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("kp.id_lomba = ?")
                params.append(id_lomba)
            rows = conn.execute(
                f"""
                SELECT kp.*, l.kode_lomba, l.nama_lomba, p.id_periode, p.tahun, p.nama_periode,
                       (SELECT COUNT(*) FROM peserta_komet pk WHERE pk.id_kelompok = kp.id_kelompok) AS jumlah_anggota,
                       COALESCE(pd.status_pendaftaran, 'Belum Terdaftar') AS status_pendaftaran
                FROM kelompok_peserta kp
                JOIN lomba l ON kp.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                LEFT JOIN pendaftaran pd ON pd.id_kelompok = kp.id_kelompok AND pd.id_lomba = kp.id_lomba
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, kp.id_lomba ASC, kp.nama_kelompok ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        nama_sekolah = clean_str(b.get("nama_sekolah"))
        nama_kelompok = clean_str(b.get("nama_kelompok"))
        grup_id = clean_str(b.get("grup_id"))

        if not (id_lomba and nama_sekolah and nama_kelompok and grup_id):
            return fail("Lomba, nama sekolah, nama tim, dan Grup ID wajib diisi.")

        cur = conn.execute(
            """
            INSERT INTO kelompok_peserta (id_lomba, nama_sekolah, nama_kelompok, grup_id)
            VALUES (?, ?, ?, ?)
            """,
            (id_lomba, nama_sekolah, nama_kelompok, grup_id),
        )
        conn.commit()
        return ok({"id_kelompok": cur.lastrowid}, f"Tim \"{nama_kelompok}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/tim/<int:item_id>", methods=["PUT", "DELETE"])
def api_tim_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_kelompok, nama_kelompok FROM kelompok_peserta WHERE id_kelompok = ?",
            (item_id,),
        ).fetchone()
        if not exists:
            return fail("Data tim tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM kelompok_peserta WHERE id_kelompok = ?", (item_id,))
            conn.commit()
            return ok(message=f"Tim \"{exists['nama_kelompok']}\" berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        nama_sekolah = clean_str(b.get("nama_sekolah"))
        nama_kelompok = clean_str(b.get("nama_kelompok"))
        grup_id = clean_str(b.get("grup_id"))

        if not (id_lomba and nama_sekolah and nama_kelompok and grup_id):
            return fail("Lomba, nama sekolah, nama tim, dan Grup ID wajib diisi.")

        conn.execute(
            """
            UPDATE kelompok_peserta
            SET id_lomba = ?, nama_sekolah = ?, nama_kelompok = ?, grup_id = ?
            WHERE id_kelompok = ?
            """,
            (id_lomba, nama_sekolah, nama_kelompok, grup_id, item_id),
        )
        conn.commit()
        return ok(message=f"Tim \"{nama_kelompok}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 4. CRUD Anggota Tim (peserta_komet + sinkron nomor_peserta/ruangan/kehadiran)
# ---------------------------------------------------------------------------

@app.route("/api/anggota", methods=["GET", "POST"])
def api_anggota():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            id_kelompok = parse_int(request.args.get("id_kelompok"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("kp.id_lomba = ?")
                params.append(id_lomba)
            if id_kelompok:
                where.append("pk.id_kelompok = ?")
                params.append(id_kelompok)
            rows = conn.execute(
                f"""
                SELECT pk.id_peserta, pk.id_kelompok, pk.nama_lengkap, pk.email,
                       pk.jenis_kelamin, pk.kelas,
                       kp.nama_kelompok, kp.nama_sekolah, kp.grup_id, kp.id_lomba,
                       l.kode_lomba, p.tahun,
                       np.id_nomor, np.nomor_peserta,
                       pr.id_pembagian, pr.id_ruangan,
                       r.nama_ruangan,
                       COALESCE(kh.status_kehadiran, 'Belum Diisi') AS status_kehadiran,
                       COALESCE((SELECT SUM(pp.poin_penalti) FROM penalti_peserta pp WHERE pp.id_pembagian = pr.id_pembagian), 0) AS total_penalti
                FROM peserta_komet pk
                JOIN kelompok_peserta kp ON pk.id_kelompok = kp.id_kelompok
                JOIN lomba l ON kp.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                LEFT JOIN nomor_peserta np ON np.id_peserta = pk.id_peserta AND np.id_lomba = kp.id_lomba
                LEFT JOIN pembagian_ruangan pr ON pr.id_nomor = np.id_nomor
                LEFT JOIN ruangan r ON pr.id_ruangan = r.id_ruangan
                LEFT JOIN kehadiran_peserta kh ON kh.id_pembagian = pr.id_pembagian
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, kp.nama_kelompok ASC, COALESCE(np.nomor_peserta, 'ZZZ') ASC, pk.nama_lengkap ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_kelompok = parse_int(b.get("id_kelompok"))
        nama_lengkap = clean_str(b.get("nama_lengkap"))
        email = clean_str(b.get("email"))
        jenis_kelamin = clean_str(b.get("jenis_kelamin")) or "L"
        kelas = clean_str(b.get("kelas"))
        nomor = clean_str(b.get("nomor_peserta"))
        id_ruangan = parse_int(b.get("id_ruangan"))
        status_kehadiran = clean_str(b.get("status_kehadiran")) or "Belum Diisi"

        if not (id_kelompok and nama_lengkap and email):
            return fail("Tim, nama lengkap, dan email anggota wajib diisi.")

        tim = conn.execute(
            "SELECT id_lomba, grup_id FROM kelompok_peserta WHERE id_kelompok = ?",
            (id_kelompok,),
        ).fetchone()
        if not tim:
            return fail("Tim yang dipilih tidak ditemukan.", 404)

        cur = conn.execute(
            """
            INSERT INTO peserta_komet (id_kelompok, nama_lengkap, email, jenis_kelamin, kelas)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_kelompok, nama_lengkap, email, jenis_kelamin, kelas),
        )
        id_peserta = cur.lastrowid

        # Opsional tetapi konsisten: otomatis buat nomor_peserta, pembagian_ruangan, kehadiran_peserta
        if nomor:
            cur_n = conn.execute(
                """
                INSERT INTO nomor_peserta (id_peserta, id_lomba, nomor_peserta, grup_id, tanggal_terbit)
                VALUES (?, ?, ?, ?, ?)
                """,
                (id_peserta, tim["id_lomba"], nomor, tim["grup_id"], date.today().isoformat()),
            )
            id_nomor = cur_n.lastrowid
            if id_ruangan:
                cur_pr = conn.execute(
                    "INSERT INTO pembagian_ruangan (id_ruangan, id_nomor) VALUES (?, ?)",
                    (id_ruangan, id_nomor),
                )
                conn.execute(
                    "INSERT INTO kehadiran_peserta (id_pembagian, status_kehadiran) VALUES (?, ?)",
                    (cur_pr.lastrowid, status_kehadiran),
                )

        conn.commit()
        return ok({"id_peserta": id_peserta}, f"Anggota \"{nama_lengkap}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/anggota/<int:item_id>", methods=["PUT", "DELETE"])
def api_anggota_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_peserta, nama_lengkap FROM peserta_komet WHERE id_peserta = ?",
            (item_id,),
        ).fetchone()
        if not exists:
            return fail("Data anggota tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM peserta_komet WHERE id_peserta = ?", (item_id,))
            conn.commit()
            return ok(message=f"Anggota \"{exists['nama_lengkap']}\" berhasil dihapus.")

        b = get_json_body()
        id_kelompok = parse_int(b.get("id_kelompok"))
        nama_lengkap = clean_str(b.get("nama_lengkap"))
        email = clean_str(b.get("email"))
        jenis_kelamin = clean_str(b.get("jenis_kelamin")) or "L"
        kelas = clean_str(b.get("kelas"))
        nomor = clean_str(b.get("nomor_peserta"))
        id_ruangan = parse_int(b.get("id_ruangan"))
        status_kehadiran = clean_str(b.get("status_kehadiran")) or "Belum Diisi"

        if not (id_kelompok and nama_lengkap and email):
            return fail("Tim, nama lengkap, dan email anggota wajib diisi.")

        tim = conn.execute(
            "SELECT id_lomba, grup_id FROM kelompok_peserta WHERE id_kelompok = ?",
            (id_kelompok,),
        ).fetchone()
        if not tim:
            return fail("Tim yang dipilih tidak ditemukan.", 404)

        conn.execute(
            """
            UPDATE peserta_komet
            SET id_kelompok = ?, nama_lengkap = ?, email = ?, jenis_kelamin = ?, kelas = ?
            WHERE id_peserta = ?
            """,
            (id_kelompok, nama_lengkap, email, jenis_kelamin, kelas, item_id),
        )

        # Sinkronkan nomor peserta / ruangan / kehadiran jika diisi
        existing_nom = conn.execute(
            "SELECT id_nomor FROM nomor_peserta WHERE id_peserta = ? AND id_lomba = ?",
            (item_id, tim["id_lomba"]),
        ).fetchone()

        if nomor:
            if existing_nom:
                id_nomor = existing_nom["id_nomor"]
                conn.execute(
                    "UPDATE nomor_peserta SET nomor_peserta = ?, grup_id = ? WHERE id_nomor = ?",
                    (nomor, tim["grup_id"], id_nomor),
                )
            else:
                cur_n = conn.execute(
                    """
                    INSERT INTO nomor_peserta (id_peserta, id_lomba, nomor_peserta, grup_id, tanggal_terbit)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (item_id, tim["id_lomba"], nomor, tim["grup_id"], date.today().isoformat()),
                )
                id_nomor = cur_n.lastrowid

            existing_pr = conn.execute(
                "SELECT id_pembagian FROM pembagian_ruangan WHERE id_nomor = ?", (id_nomor,)
            ).fetchone()
            if id_ruangan:
                if existing_pr:
                    id_pemb = existing_pr["id_pembagian"]
                    conn.execute(
                        "UPDATE pembagian_ruangan SET id_ruangan = ? WHERE id_pembagian = ?",
                        (id_ruangan, id_pemb),
                    )
                else:
                    cur_pr = conn.execute(
                        "INSERT INTO pembagian_ruangan (id_ruangan, id_nomor) VALUES (?, ?)",
                        (id_ruangan, id_nomor),
                    )
                    id_pemb = cur_pr.lastrowid

                existing_kh = conn.execute(
                    "SELECT id_kehadiran FROM kehadiran_peserta WHERE id_pembagian = ?", (id_pemb,)
                ).fetchone()
                if existing_kh:
                    conn.execute(
                        "UPDATE kehadiran_peserta SET status_kehadiran = ? WHERE id_pembagian = ?",
                        (status_kehadiran, id_pemb),
                    )
                else:
                    conn.execute(
                        "INSERT INTO kehadiran_peserta (id_pembagian, status_kehadiran) VALUES (?, ?)",
                        (id_pemb, status_kehadiran),
                    )

        conn.commit()
        return ok(message=f"Anggota \"{nama_lengkap}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 5. CRUD Pendaftaran
# ---------------------------------------------------------------------------

@app.route("/api/pendaftaran", methods=["GET", "POST"])
def api_pendaftaran():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("pd.id_lomba = ?")
                params.append(id_lomba)
            rows = conn.execute(
                f"""
                SELECT pd.*, l.kode_lomba, l.nama_lomba, p.tahun,
                       kp.nama_kelompok, kp.nama_sekolah,
                       (SELECT COUNT(*) FROM peserta_komet pk WHERE pk.id_kelompok = kp.id_kelompok) AS jumlah_anggota
                FROM pendaftaran pd
                JOIN lomba l ON pd.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                JOIN kelompok_peserta kp ON pd.id_kelompok = kp.id_kelompok
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, pd.tanggal_daftar DESC, pd.id_pendaftaran DESC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_kelompok = parse_int(b.get("id_kelompok"))
        kode = clean_str(b.get("kode_pendaftaran"))
        tgl = clean_str(b.get("tanggal_daftar")) or date.today().isoformat()
        status = clean_str(b.get("status_pendaftaran")) or "Menunggu"
        catatan = clean_str(b.get("catatan"))

        if not (id_lomba and id_kelompok and kode):
            return fail("Lomba, tim, dan kode pendaftaran wajib diisi.")

        tim = conn.execute("SELECT id_lomba FROM kelompok_peserta WHERE id_kelompok = ?", (id_kelompok,)).fetchone()
        if not tim or tim["id_lomba"] != id_lomba:
            return fail("Tim yang dipilih tidak terdaftar pada lomba tersebut.")

        cur = conn.execute(
            """
            INSERT INTO pendaftaran
                (id_lomba, id_kelompok, kode_pendaftaran, tanggal_daftar, status_pendaftaran, catatan)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_lomba, id_kelompok, kode, tgl, status, catatan),
        )
        conn.commit()
        return ok({"id_pendaftaran": cur.lastrowid}, f"Pendaftaran \"{kode}\" berhasil disimpan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/pendaftaran/<int:item_id>", methods=["PUT", "DELETE"])
def api_pendaftaran_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_pendaftaran, kode_pendaftaran FROM pendaftaran WHERE id_pendaftaran = ?",
            (item_id,),
        ).fetchone()
        if not exists:
            return fail("Data pendaftaran tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM pendaftaran WHERE id_pendaftaran = ?", (item_id,))
            conn.commit()
            return ok(message=f"Pendaftaran \"{exists['kode_pendaftaran']}\" berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_kelompok = parse_int(b.get("id_kelompok"))
        kode = clean_str(b.get("kode_pendaftaran"))
        tgl = clean_str(b.get("tanggal_daftar")) or date.today().isoformat()
        status = clean_str(b.get("status_pendaftaran")) or "Menunggu"
        catatan = clean_str(b.get("catatan"))

        if not (id_lomba and id_kelompok and kode):
            return fail("Lomba, tim, dan kode pendaftaran wajib diisi.")

        tim = conn.execute("SELECT id_lomba FROM kelompok_peserta WHERE id_kelompok = ?", (id_kelompok,)).fetchone()
        if not tim or tim["id_lomba"] != id_lomba:
            return fail("Tim yang dipilih tidak sesuai dengan lomba tersebut.")

        conn.execute(
            """
            UPDATE pendaftaran
            SET id_lomba = ?, id_kelompok = ?, kode_pendaftaran = ?,
                tanggal_daftar = ?, status_pendaftaran = ?, catatan = ?
            WHERE id_pendaftaran = ?
            """,
            (id_lomba, id_kelompok, kode, tgl, status, catatan, item_id),
        )
        conn.commit()
        return ok(message=f"Pendaftaran \"{kode}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 6. CRUD Jadwal
# ---------------------------------------------------------------------------

@app.route("/api/jadwal", methods=["GET", "POST"])
def api_jadwal():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("j.id_lomba = ?")
                params.append(id_lomba)
            rows = conn.execute(
                f"""
                SELECT j.*, l.kode_lomba, l.nama_lomba, p.tahun,
                       r.nama_ruangan, r.kode_ruangan
                FROM jadwal j
                JOIN lomba l ON j.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                LEFT JOIN ruangan r ON j.id_ruangan = r.id_ruangan
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, j.tanggal ASC, j.waktu_mulai ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_ruangan = parse_int(b.get("id_ruangan"))
        nama_kegiatan = clean_str(b.get("nama_kegiatan"))
        tanggal = clean_str(b.get("tanggal"))
        waktu_mulai = clean_str(b.get("waktu_mulai"))
        waktu_selesai = clean_str(b.get("waktu_selesai"))
        lokasi = clean_str(b.get("lokasi"))
        keterangan = clean_str(b.get("keterangan"))

        if not (id_lomba and nama_kegiatan and tanggal and waktu_mulai and waktu_selesai):
            return fail("Lomba, nama kegiatan, tanggal, waktu mulai, dan waktu selesai wajib diisi.")
        if waktu_selesai <= waktu_mulai:
            return fail("Waktu selesai harus lebih besar dari waktu mulai.")

        cur = conn.execute(
            """
            INSERT INTO jadwal
                (id_lomba, id_ruangan, nama_kegiatan, tanggal, waktu_mulai, waktu_selesai, lokasi, keterangan)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (id_lomba, id_ruangan, nama_kegiatan, tanggal, waktu_mulai, waktu_selesai, lokasi, keterangan),
        )
        conn.commit()
        return ok({"id_jadwal": cur.lastrowid}, f"Jadwal \"{nama_kegiatan}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/jadwal/<int:item_id>", methods=["PUT", "DELETE"])
def api_jadwal_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_jadwal, nama_kegiatan FROM jadwal WHERE id_jadwal = ?", (item_id,)
        ).fetchone()
        if not exists:
            return fail("Data jadwal tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM jadwal WHERE id_jadwal = ?", (item_id,))
            conn.commit()
            return ok(message=f"Jadwal \"{exists['nama_kegiatan']}\" berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_ruangan = parse_int(b.get("id_ruangan"))
        nama_kegiatan = clean_str(b.get("nama_kegiatan"))
        tanggal = clean_str(b.get("tanggal"))
        waktu_mulai = clean_str(b.get("waktu_mulai"))
        waktu_selesai = clean_str(b.get("waktu_selesai"))
        lokasi = clean_str(b.get("lokasi"))
        keterangan = clean_str(b.get("keterangan"))

        if not (id_lomba and nama_kegiatan and tanggal and waktu_mulai and waktu_selesai):
            return fail("Lomba, nama kegiatan, tanggal, waktu mulai, dan waktu selesai wajib diisi.")
        if waktu_selesai <= waktu_mulai:
            return fail("Waktu selesai harus lebih besar dari waktu mulai.")

        conn.execute(
            """
            UPDATE jadwal
            SET id_lomba = ?, id_ruangan = ?, nama_kegiatan = ?, tanggal = ?,
                waktu_mulai = ?, waktu_selesai = ?, lokasi = ?, keterangan = ?
            WHERE id_jadwal = ?
            """,
            (id_lomba, id_ruangan, nama_kegiatan, tanggal, waktu_mulai, waktu_selesai, lokasi, keterangan, item_id),
        )
        conn.commit()
        return ok(message=f"Jadwal \"{nama_kegiatan}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 7. CRUD Data Juri
# ---------------------------------------------------------------------------

@app.route("/api/juri", methods=["GET", "POST"])
def api_juri():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("j.id_lomba = ?")
                params.append(id_lomba)
            rows = conn.execute(
                f"""
                SELECT j.*, l.kode_lomba, l.nama_lomba, p.tahun,
                       (SELECT COUNT(*) FROM penilaian pn WHERE pn.id_juri = j.id_juri) AS jumlah_penilaian
                FROM juri j
                JOIN lomba l ON j.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, j.kode_juri ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        kode = clean_str(b.get("kode_juri"))
        nama = clean_str(b.get("nama_juri"))
        instansi = clean_str(b.get("instansi"))
        email = clean_str(b.get("email")) or None
        no_hp = clean_str(b.get("no_hp"))
        bidang = clean_str(b.get("bidang_keahlian"))

        if not (id_lomba and kode and nama):
            return fail("Lomba, kode juri, dan nama juri wajib diisi.")

        cur = conn.execute(
            """
            INSERT INTO juri (id_lomba, kode_juri, nama_juri, instansi, email, no_hp, bidang_keahlian)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (id_lomba, kode, nama, instansi, email, no_hp, bidang),
        )
        conn.commit()
        return ok({"id_juri": cur.lastrowid}, f"Juri \"{nama}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/juri/<int:item_id>", methods=["PUT", "DELETE"])
def api_juri_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_juri, nama_juri FROM juri WHERE id_juri = ?", (item_id,)
        ).fetchone()
        if not exists:
            return fail("Data juri tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM juri WHERE id_juri = ?", (item_id,))
            conn.commit()
            return ok(message=f"Juri \"{exists['nama_juri']}\" berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        kode = clean_str(b.get("kode_juri"))
        nama = clean_str(b.get("nama_juri"))
        instansi = clean_str(b.get("instansi"))
        email = clean_str(b.get("email")) or None
        no_hp = clean_str(b.get("no_hp"))
        bidang = clean_str(b.get("bidang_keahlian"))

        if not (id_lomba and kode and nama):
            return fail("Lomba, kode juri, dan nama juri wajib diisi.")

        conn.execute(
            """
            UPDATE juri
            SET id_lomba = ?, kode_juri = ?, nama_juri = ?, instansi = ?,
                email = ?, no_hp = ?, bidang_keahlian = ?
            WHERE id_juri = ?
            """,
            (id_lomba, kode, nama, instansi, email, no_hp, bidang, item_id),
        )
        conn.commit()
        return ok(message=f"Juri \"{nama}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 8. CRUD Kriteria Penilaian
# ---------------------------------------------------------------------------

@app.route("/api/kriteria", methods=["GET", "POST"])
def api_kriteria():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("k.id_lomba = ?")
                params.append(id_lomba)
            rows = conn.execute(
                f"""
                SELECT k.*, l.kode_lomba, l.nama_lomba, p.tahun
                FROM kriteria_penilaian k
                JOIN lomba l ON k.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, k.kode_kriteria ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        kode = clean_str(b.get("kode_kriteria"))
        nama = clean_str(b.get("nama_kriteria"))
        bobot = parse_float(b.get("bobot"))
        nilai_maks = parse_float(b.get("nilai_maks"), 100.0)
        deskripsi = clean_str(b.get("deskripsi"))

        if not (id_lomba and kode and nama and bobot is not None):
            return fail("Lomba, kode kriteria, nama kriteria, dan bobot wajib diisi.")
        if bobot <= 0 or nilai_maks <= 0:
            return fail("Bobot dan nilai maksimal harus lebih besar dari 0.")

        cur = conn.execute(
            """
            INSERT INTO kriteria_penilaian
                (id_lomba, kode_kriteria, nama_kriteria, bobot, nilai_maks, deskripsi)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_lomba, kode, nama, bobot, nilai_maks, deskripsi),
        )
        conn.commit()
        return ok({"id_kriteria": cur.lastrowid}, f"Kriteria \"{nama}\" berhasil ditambahkan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/kriteria/<int:item_id>", methods=["PUT", "DELETE"])
def api_kriteria_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_kriteria, nama_kriteria FROM kriteria_penilaian WHERE id_kriteria = ?",
            (item_id,),
        ).fetchone()
        if not exists:
            return fail("Kriteria penilaian tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM kriteria_penilaian WHERE id_kriteria = ?", (item_id,))
            conn.commit()
            return ok(message=f"Kriteria \"{exists['nama_kriteria']}\" berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        kode = clean_str(b.get("kode_kriteria"))
        nama = clean_str(b.get("nama_kriteria"))
        bobot = parse_float(b.get("bobot"))
        nilai_maks = parse_float(b.get("nilai_maks"), 100.0)
        deskripsi = clean_str(b.get("deskripsi"))

        if not (id_lomba and kode and nama and bobot is not None):
            return fail("Lomba, kode kriteria, nama kriteria, dan bobot wajib diisi.")
        if bobot <= 0 or nilai_maks <= 0:
            return fail("Bobot dan nilai maksimal harus lebih besar dari 0.")

        conn.execute(
            """
            UPDATE kriteria_penilaian
            SET id_lomba = ?, kode_kriteria = ?, nama_kriteria = ?,
                bobot = ?, nilai_maks = ?, deskripsi = ?
            WHERE id_kriteria = ?
            """,
            (id_lomba, kode, nama, bobot, nilai_maks, deskripsi, item_id),
        )
        conn.commit()
        return ok(message=f"Kriteria \"{nama}\" berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 9. CRUD Penilaian
# ---------------------------------------------------------------------------

def validate_penilaian_relations(conn, id_lomba, id_kelompok, id_juri, id_kriteria, nilai):
    if not (id_lomba and id_kelompok and id_juri and id_kriteria and nilai is not None):
        return "Lomba, tim, juri, kriteria, dan nilai wajib diisi."

    t = conn.execute("SELECT id_lomba FROM kelompok_peserta WHERE id_kelompok = ?", (id_kelompok,)).fetchone()
    j = conn.execute("SELECT id_lomba FROM juri WHERE id_juri = ?", (id_juri,)).fetchone()
    k = conn.execute("SELECT id_lomba, nilai_maks FROM kriteria_penilaian WHERE id_kriteria = ?", (id_kriteria,)).fetchone()

    if not t or t["id_lomba"] != id_lomba:
        return "Tim yang dipilih tidak berasal dari lomba tersebut."
    if not j or j["id_lomba"] != id_lomba:
        return "Juri yang dipilih tidak bertugas pada lomba tersebut."
    if not k or k["id_lomba"] != id_lomba:
        return "Kriteria yang dipilih tidak berlaku pada lomba tersebut."
    if nilai < 0 or nilai > k["nilai_maks"]:
        return f"Nilai harus berada pada rentang 0 hingga {k['nilai_maks']:g}."
    return None


@app.route("/api/penilaian", methods=["GET", "POST"])
def api_penilaian():
    conn = db()
    try:
        if request.method == "GET":
            id_periode = parse_int(request.args.get("id_periode"))
            id_lomba = parse_int(request.args.get("id_lomba"))
            id_kelompok = parse_int(request.args.get("id_kelompok"))
            where, params = ["1=1"], []
            if id_periode:
                where.append("l.id_periode = ?")
                params.append(id_periode)
            if id_lomba:
                where.append("pn.id_lomba = ?")
                params.append(id_lomba)
            if id_kelompok:
                where.append("pn.id_kelompok = ?")
                params.append(id_kelompok)
            rows = conn.execute(
                f"""
                SELECT pn.*, l.kode_lomba, p.tahun,
                       kp.nama_kelompok,
                       j.nama_juri, j.kode_juri,
                       k.nama_kriteria, k.bobot, k.nilai_maks
                FROM penilaian pn
                JOIN lomba l ON pn.id_lomba = l.id_lomba
                JOIN periode_mathfest p ON l.id_periode = p.id_periode
                JOIN kelompok_peserta kp ON pn.id_kelompok = kp.id_kelompok
                JOIN juri j ON pn.id_juri = j.id_juri
                JOIN kriteria_penilaian k ON pn.id_kriteria = k.id_kriteria
                WHERE {' AND '.join(where)}
                ORDER BY p.tahun DESC, kp.nama_kelompok ASC, j.kode_juri ASC, k.kode_kriteria ASC
                """,
                params,
            ).fetchall()
            return ok([dict(r) for r in rows])

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_kelompok = parse_int(b.get("id_kelompok"))
        id_juri = parse_int(b.get("id_juri"))
        id_kriteria = parse_int(b.get("id_kriteria"))
        nilai = parse_float(b.get("nilai"))
        catatan = clean_str(b.get("catatan"))

        err = validate_penilaian_relations(conn, id_lomba, id_kelompok, id_juri, id_kriteria, nilai)
        if err:
            return fail(err)

        cur = conn.execute(
            """
            INSERT INTO penilaian (id_lomba, id_kelompok, id_juri, id_kriteria, nilai, catatan)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_lomba, id_kelompok, id_juri, id_kriteria, nilai, catatan),
        )
        conn.commit()
        return ok({"id_penilaian": cur.lastrowid}, "Nilai berhasil disimpan.", 201)
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


@app.route("/api/penilaian/<int:item_id>", methods=["PUT", "DELETE"])
def api_penilaian_item(item_id):
    conn = db()
    try:
        exists = conn.execute(
            "SELECT id_penilaian FROM penilaian WHERE id_penilaian = ?", (item_id,)
        ).fetchone()
        if not exists:
            return fail("Data penilaian tidak ditemukan.", 404)

        if request.method == "DELETE":
            conn.execute("DELETE FROM penilaian WHERE id_penilaian = ?", (item_id,))
            conn.commit()
            return ok(message="Data penilaian berhasil dihapus.")

        b = get_json_body()
        id_lomba = parse_int(b.get("id_lomba"))
        id_kelompok = parse_int(b.get("id_kelompok"))
        id_juri = parse_int(b.get("id_juri"))
        id_kriteria = parse_int(b.get("id_kriteria"))
        nilai = parse_float(b.get("nilai"))
        catatan = clean_str(b.get("catatan"))

        err = validate_penilaian_relations(conn, id_lomba, id_kelompok, id_juri, id_kriteria, nilai)
        if err:
            return fail(err)

        conn.execute(
            """
            UPDATE penilaian
            SET id_lomba = ?, id_kelompok = ?, id_juri = ?, id_kriteria = ?,
                nilai = ?, catatan = ?, waktu_nilai = datetime('now', 'localtime')
            WHERE id_penilaian = ?
            """,
            (id_lomba, id_kelompok, id_juri, id_kriteria, nilai, catatan, item_id),
        )
        conn.commit()
        return ok(message="Data penilaian berhasil diperbarui.")
    except sqlite3.IntegrityError as exc:
        return fail(translate_integrity_error(exc), 409)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# PERHITUNGAN & HASIL
# ---------------------------------------------------------------------------

@app.route("/api/rekap/pendaftaran")
def api_rekap_pendaftaran():
    id_periode = parse_int(request.args.get("id_periode"))
    id_lomba = parse_int(request.args.get("id_lomba"))
    conn = db()
    try:
        where, params = ["1=1"], []
        if id_periode:
            where.append("l.id_periode = ?")
            params.append(id_periode)
        if id_lomba:
            where.append("kp.id_lomba = ?")
            params.append(id_lomba)

        teams = conn.execute(
            f"""
            SELECT kp.id_kelompok, kp.nama_kelompok, kp.nama_sekolah, kp.grup_id,
                   l.kode_lomba, l.nama_lomba, p.tahun,
                   COALESCE(pd.kode_pendaftaran, '-') AS kode_pendaftaran,
                   COALESCE(pd.tanggal_daftar, '-') AS tanggal_daftar,
                   COALESCE(pd.status_pendaftaran, 'Belum Terdaftar') AS status_pendaftaran,
                   (SELECT COUNT(*) FROM peserta_komet pk WHERE pk.id_kelompok = kp.id_kelompok) AS jumlah_peserta,
                   (SELECT COUNT(*) FROM peserta_komet pk
                      JOIN nomor_peserta np ON np.id_peserta = pk.id_peserta AND np.id_lomba = kp.id_lomba
                      JOIN pembagian_ruangan pr ON pr.id_nomor = np.id_nomor
                      JOIN kehadiran_peserta kh ON kh.id_pembagian = pr.id_pembagian
                    WHERE pk.id_kelompok = kp.id_kelompok AND kh.status_kehadiran = 'Hadir') AS jumlah_hadir
            FROM kelompok_peserta kp
            JOIN lomba l ON kp.id_lomba = l.id_lomba
            JOIN periode_mathfest p ON l.id_periode = p.id_periode
            LEFT JOIN pendaftaran pd ON pd.id_kelompok = kp.id_kelompok AND pd.id_lomba = kp.id_lomba
            WHERE {' AND '.join(where)}
            ORDER BY p.tahun DESC, kp.nama_kelompok ASC
            """,
            params,
        ).fetchall()

        team_list = [dict(r) for r in teams]
        status_summary = {}
        total_peserta = 0
        total_hadir = 0
        for t in team_list:
            st = t["status_pendaftaran"]
            status_summary[st] = status_summary.get(st, 0) + 1
            total_peserta += t["jumlah_peserta"]
            total_hadir += t["jumlah_hadir"]

        return ok(
            {
                "total_tim": len(team_list),
                "total_peserta": total_peserta,
                "total_hadir": total_hadir,
                "status_breakdown": status_summary,
                "teams": team_list,
            }
        )
    finally:
        conn.close()


@app.route("/api/rekap/penilaian")
def api_rekap_penilaian():
    id_periode = parse_int(request.args.get("id_periode"))
    id_lomba = parse_int(request.args.get("id_lomba"))
    conn = db()
    try:
        where, params = ["1=1"], []
        if id_periode:
            where.append("l.id_periode = ?")
            params.append(id_periode)
        if id_lomba:
            where.append("l.id_lomba = ?")
            params.append(id_lomba)

        lomba_rows = conn.execute(
            f"""
            SELECT l.id_lomba, l.kode_lomba, l.nama_lomba, p.tahun, p.nama_periode
            FROM lomba l
            JOIN periode_mathfest p ON l.id_periode = p.id_periode
            WHERE {' AND '.join(where)}
            ORDER BY p.tahun DESC, l.id_lomba ASC
            """,
            params,
        ).fetchall()

        sections = []
        for lmb in lomba_rows:
            lid = lmb["id_lomba"]
            kriteria = [
                dict(r)
                for r in conn.execute(
                    "SELECT id_kriteria, kode_kriteria, nama_kriteria, bobot, nilai_maks FROM kriteria_penilaian WHERE id_lomba = ? ORDER BY kode_kriteria",
                    (lid,),
                ).fetchall()
            ]
            juri = [
                dict(r)
                for r in conn.execute(
                    "SELECT id_juri, kode_juri, nama_juri FROM juri WHERE id_lomba = ? ORDER BY kode_juri",
                    (lid,),
                ).fetchall()
            ]
            teams = [
                dict(r)
                for r in conn.execute(
                    "SELECT id_kelompok, nama_kelompok, nama_sekolah FROM kelompok_peserta WHERE id_lomba = ? ORDER BY nama_kelompok",
                    (lid,),
                ).fetchall()
            ]
            raw_scores = conn.execute(
                """
                SELECT pn.id_kelompok, pn.id_juri, pn.id_kriteria, pn.nilai
                FROM penilaian pn
                WHERE pn.id_lomba = ?
                """,
                (lid,),
            ).fetchall()

            score_lookup = {}
            for s in raw_scores:
                score_lookup[(s["id_kelompok"], s["id_juri"], s["id_kriteria"])] = s["nilai"]

            rows = []
            for t in teams:
                per_juri = []
                total_semua = 0.0
                count_semua = 0
                for j in juri:
                    vals_k = {}
                    sub_total = 0.0
                    sub_count = 0
                    for k in kriteria:
                        v = score_lookup.get((t["id_kelompok"], j["id_juri"], k["id_kriteria"]))
                        vals_k[str(k["id_kriteria"])] = v
                        if v is not None:
                            sub_total += v
                            sub_count += 1
                            total_semua += v
                            count_semua += 1
                    per_juri.append(
                        {
                            "id_juri": j["id_juri"],
                            "nama_juri": j["nama_juri"],
                            "nilai_kriteria": vals_k,
                            "subtotal": round(sub_total, 2),
                            "rata_rata": round(sub_total / sub_count, 2) if sub_count else None,
                        }
                    )
                rows.append(
                    {
                        "id_kelompok": t["id_kelompok"],
                        "nama_kelompok": t["nama_kelompok"],
                        "nama_sekolah": t["nama_sekolah"],
                        "per_juri": per_juri,
                        "total_nilai": round(total_semua, 2),
                        "rata_rata": round(total_semua / count_semua, 2) if count_semua else 0.0,
                    }
                )

            sections.append(
                {
                    "id_lomba": lid,
                    "kode_lomba": lmb["kode_lomba"],
                    "nama_lomba": lmb["nama_lomba"],
                    "tahun": lmb["tahun"],
                    "kriteria": kriteria,
                    "juri": juri,
                    "rows": rows,
                }
            )
        return ok(sections)
    finally:
        conn.close()


@app.route("/api/hasil")
def api_hasil():
    id_periode = parse_int(request.args.get("id_periode"))
    id_lomba = parse_int(request.args.get("id_lomba"))
    conn = db()
    try:
        return ok(compute_hasil_lomba(conn, id_lomba=id_lomba, id_periode=id_periode))
    finally:
        conn.close()


@app.route("/api/arsip")
def api_arsip():
    id_periode = parse_int(request.args.get("id_periode"))
    conn = db()
    try:
        periodes = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM periode_mathfest ORDER BY tahun DESC, id_periode DESC"
            ).fetchall()
        ]
        if not periodes:
            return ok({"periodes": [], "selected": None, "summary": {}, "hasil_lomba": [], "jadwal": [], "juri": []})

        selected = None
        if id_periode:
            selected = next((p for p in periodes if p["id_periode"] == id_periode), None)
        if not selected:
            selected = periodes[0]

        pid = selected["id_periode"]
        summary = {
            "jumlah_lomba": conn.execute("SELECT COUNT(*) FROM lomba WHERE id_periode = ?", (pid,)).fetchone()[0],
            "jumlah_tim": conn.execute(
                "SELECT COUNT(*) FROM kelompok_peserta kp JOIN lomba l ON kp.id_lomba = l.id_lomba WHERE l.id_periode = ?",
                (pid,),
            ).fetchone()[0],
            "jumlah_peserta": conn.execute(
                """
                SELECT COUNT(*) FROM peserta_komet pk
                JOIN kelompok_peserta kp ON pk.id_kelompok = kp.id_kelompok
                JOIN lomba l ON kp.id_lomba = l.id_lomba
                WHERE l.id_periode = ?
                """,
                (pid,),
            ).fetchone()[0],
            "jumlah_pendaftaran": conn.execute(
                "SELECT COUNT(*) FROM pendaftaran pd JOIN lomba l ON pd.id_lomba = l.id_lomba WHERE l.id_periode = ?",
                (pid,),
            ).fetchone()[0],
            "jumlah_juri": conn.execute(
                "SELECT COUNT(*) FROM juri j JOIN lomba l ON j.id_lomba = l.id_lomba WHERE l.id_periode = ?",
                (pid,),
            ).fetchone()[0],
            "jumlah_penilaian": conn.execute(
                "SELECT COUNT(*) FROM penilaian pn JOIN lomba l ON pn.id_lomba = l.id_lomba WHERE l.id_periode = ?",
                (pid,),
            ).fetchone()[0],
            "total_penalti": conn.execute(
                """
                SELECT COALESCE(SUM(pp.poin_penalti), 0)
                FROM penalti_peserta pp
                JOIN pembagian_ruangan pr ON pp.id_pembagian = pr.id_pembagian
                JOIN nomor_peserta np ON pr.id_nomor = np.id_nomor
                JOIN lomba l ON np.id_lomba = l.id_lomba
                WHERE l.id_periode = ?
                """,
                (pid,),
            ).fetchone()[0],
        }

        hasil_lomba = compute_hasil_lomba(conn, id_periode=pid)
        jadwal = [
            dict(r)
            for r in conn.execute(
                """
                SELECT j.*, l.kode_lomba, l.nama_lomba, r.nama_ruangan
                FROM jadwal j
                JOIN lomba l ON j.id_lomba = l.id_lomba
                LEFT JOIN ruangan r ON j.id_ruangan = r.id_ruangan
                WHERE l.id_periode = ?
                ORDER BY j.tanggal ASC, j.waktu_mulai ASC
                """,
                (pid,),
            ).fetchall()
        ]
        juri = [
            dict(r)
            for r in conn.execute(
                """
                SELECT j.*, l.kode_lomba
                FROM juri j
                JOIN lomba l ON j.id_lomba = l.id_lomba
                WHERE l.id_periode = ?
                ORDER BY j.kode_juri ASC
                """,
                (pid,),
            ).fetchall()
        ]
        peserta_penalti = [
            dict(r)
            for r in conn.execute(
                """
                SELECT np.nomor_peserta, pk.nama_lengkap, kp.nama_kelompok, r.nama_ruangan,
                       pp.poin_penalti, pp.jenis_pelanggaran, pp.keterangan
                FROM penalti_peserta pp
                JOIN pembagian_ruangan pr ON pp.id_pembagian = pr.id_pembagian
                JOIN ruangan r ON pr.id_ruangan = r.id_ruangan
                JOIN nomor_peserta np ON pr.id_nomor = np.id_nomor
                JOIN peserta_komet pk ON np.id_peserta = pk.id_peserta
                JOIN kelompok_peserta kp ON pk.id_kelompok = kp.id_kelompok
                JOIN lomba l ON np.id_lomba = l.id_lomba
                WHERE l.id_periode = ?
                ORDER BY pp.waktu_kejadian DESC
                """,
                (pid,),
            ).fetchall()
        ]

        return ok(
            {
                "periodes": periodes,
                "selected": selected,
                "summary": summary,
                "hasil_lomba": hasil_lomba,
                "jadwal": jadwal,
                "juri": juri,
                "penalti": peserta_penalti,
            }
        )
    finally:
        conn.close()


# Pastikan skema ekstensi tersedia saat aplikasi dijalankan
migrate_and_seed(DEFAULT_DB_PATH)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
