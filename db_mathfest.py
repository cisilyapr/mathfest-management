"""
db_mathfest.py
Helper koneksi SQLite, migrasi aman (tanpa menghapus data yang ada),
dan pengisian data dummy konsisten untuk sistem manajemen Mathfest/KOMET.
"""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "mathfest_db.db")


def get_connection(db_path=None):
    path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


EXTENSION_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pendaftaran (
    id_pendaftaran     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lomba           INTEGER NOT NULL,
    id_kelompok        INTEGER NOT NULL,
    kode_pendaftaran   TEXT NOT NULL UNIQUE,
    tanggal_daftar     TEXT NOT NULL,
    status_pendaftaran TEXT NOT NULL DEFAULT 'Menunggu'
                       CHECK (status_pendaftaran IN (
                           'Menunggu',
                           'Terverifikasi',
                           'Ditolak',
                           'Mengundurkan Diri'
                       )),
    catatan            TEXT,
    created_at         TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (id_lomba, id_kelompok),
    FOREIGN KEY (id_lomba) REFERENCES lomba(id_lomba)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (id_kelompok) REFERENCES kelompok_peserta(id_kelompok)
        ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS jadwal (
    id_jadwal     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lomba      INTEGER NOT NULL,
    id_ruangan    INTEGER,
    nama_kegiatan TEXT NOT NULL,
    tanggal       TEXT NOT NULL,
    waktu_mulai   TEXT NOT NULL,
    waktu_selesai TEXT NOT NULL,
    lokasi        TEXT,
    keterangan    TEXT,
    FOREIGN KEY (id_lomba) REFERENCES lomba(id_lomba)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (id_ruangan) REFERENCES ruangan(id_ruangan)
        ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS juri (
    id_juri         INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lomba        INTEGER NOT NULL,
    kode_juri       TEXT NOT NULL UNIQUE,
    nama_juri       TEXT NOT NULL,
    instansi        TEXT,
    email           TEXT UNIQUE,
    no_hp           TEXT,
    bidang_keahlian TEXT,
    FOREIGN KEY (id_lomba) REFERENCES lomba(id_lomba)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS kriteria_penilaian (
    id_kriteria   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lomba      INTEGER NOT NULL,
    kode_kriteria TEXT NOT NULL UNIQUE,
    nama_kriteria TEXT NOT NULL,
    bobot         REAL NOT NULL CHECK (bobot > 0),
    nilai_maks    REAL NOT NULL DEFAULT 100 CHECK (nilai_maks > 0),
    deskripsi     TEXT,
    FOREIGN KEY (id_lomba) REFERENCES lomba(id_lomba)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS penilaian (
    id_penilaian INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lomba     INTEGER NOT NULL,
    id_kelompok  INTEGER NOT NULL,
    id_juri      INTEGER NOT NULL,
    id_kriteria  INTEGER NOT NULL,
    nilai        REAL NOT NULL CHECK (nilai >= 0),
    catatan      TEXT,
    waktu_nilai  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (id_kelompok, id_juri, id_kriteria),
    FOREIGN KEY (id_lomba) REFERENCES lomba(id_lomba)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (id_kelompok) REFERENCES kelompok_peserta(id_kelompok)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (id_juri) REFERENCES juri(id_juri)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (id_kriteria) REFERENCES kriteria_penilaian(id_kriteria)
        ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_pendaftaran_lomba ON pendaftaran(id_lomba);
CREATE INDEX IF NOT EXISTS idx_pendaftaran_status ON pendaftaran(status_pendaftaran);
CREATE INDEX IF NOT EXISTS idx_jadwal_lomba ON jadwal(id_lomba);
CREATE INDEX IF NOT EXISTS idx_juri_lomba ON juri(id_lomba);
CREATE INDEX IF NOT EXISTS idx_kriteria_lomba ON kriteria_penilaian(id_lomba);
CREATE INDEX IF NOT EXISTS idx_penilaian_lomba ON penilaian(id_lomba);
CREATE INDEX IF NOT EXISTS idx_penilaian_kelompok ON penilaian(id_kelompok);
CREATE INDEX IF NOT EXISTS idx_penilaian_juri ON penilaian(id_juri);
CREATE INDEX IF NOT EXISTS idx_penilaian_kriteria ON penilaian(id_kriteria);
"""


def migrate_and_seed(db_path=None):
    """
    Pastikan tabel tambahan tersedia dan isi data dummy yang konsisten
    secara idempoten TANPA menghapus atau merusak data yang sudah ada.
    """
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        # Buat tabel tambahan jika belum ada (aman, non-destruktif)
        conn.executescript(EXTENSION_SCHEMA_SQL)
        conn.execute("PRAGMA foreign_keys = ON")

        # ------------------------------------------------------------------
        # 1. Pastikan periode arsip MF-2025 tersedia untuk fitur Arsip
        # ------------------------------------------------------------------
        p2025 = cur.execute(
            "SELECT id_periode FROM periode_mathfest WHERE kode_periode = ?",
            ("MF-2025",),
        ).fetchone()
        if not p2025:
            cur.execute(
                """
                INSERT INTO periode_mathfest
                    (kode_periode, nama_periode, tahun, tanggal_mulai, tanggal_selesai, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("MF-2025", "Mathfest 2025", 2025, "2025-08-11", "2025-08-23", "Selesai"),
            )
            id_p2025 = cur.lastrowid

            # Lomba arsip KOMET-2025
            cur.execute(
                """
                INSERT OR IGNORE INTO lomba
                    (id_periode, kode_lomba, nama_lomba, jenjang, deskripsi)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    id_p2025,
                    "KOMET-2025",
                    "KOMET 2025 (Kompetisi Matematika)",
                    "SMA/MA Sederajat",
                    "Kompetisi matematika beregu tingkat SMA/MA periode 2025 (arsip).",
                ),
            )
            id_l2025 = cur.execute(
                "SELECT id_lomba FROM lomba WHERE kode_lomba = ?", ("KOMET-2025",)
            ).fetchone()["id_lomba"]

            # Ruangan arsip 2025
            for kode_r, nama_r, pengawas in [
                ("R25-01", "Room 1 (2025)", "Pengawas Arsip 01"),
                ("R25-02", "Room 2 (2025)", "Pengawas Arsip 02"),
            ]:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO ruangan
                        (id_lomba, kode_ruangan, nama_ruangan, kapasitas, nama_pengawas, link_meeting)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2025, kode_r, nama_r, 15, pengawas, f"https://meet.example.test/{kode_r.lower()}"),
                )
            r25_map = {
                row["kode_ruangan"]: row["id_ruangan"]
                for row in cur.execute(
                    "SELECT kode_ruangan, id_ruangan FROM ruangan WHERE id_lomba = ?", (id_l2025,)
                ).fetchall()
            }

            # Tim & anggota arsip 2025 (3 tim x 3 anggota = 9 peserta fiktif)
            teams_2025 = [
                ("SMA Pelita Karya", "SMA Pelita Karya A", "810001", "R25-01", [
                    ("259001", "Arif Rahman Hakim", "arif.hakim25@example.test", "L", "XII"),
                    ("259002", "Larasati Putri", "larasati.putri25@example.test", "P", "XI"),
                    ("259003", "Yoga Pramana", "yoga.pramana25@example.test", "L", "XII"),
                ]),
                ("MAN Cipta Utama", "MAN Cipta Utama A", "810001", "R25-01", [
                    ("259004", "Salma Azzahra", "salma.azzahra25@example.test", "P", "XII"),
                    ("259005", "Farhan Aditya", "farhan.aditya25@example.test", "L", "XI"),
                    ("259006", "Nabila Kartika", "nabila.kartika25@example.test", "P", "XI"),
                ]),
                ("SMAS Garuda Muda", "SMAS Garuda Muda A", "810002", "R25-02", [
                    ("259007", "Tegar Gunawan", "tegar.gunawan25@example.test", "L", "XII"),
                    ("259008", "Dina Rahmawati", "dina.rahma25@example.test", "P", "XI"),
                    ("259009", "Eko Prasetyo", "eko.prasetyo25@example.test", "L", "X"),
                ]),
            ]
            t25_ids = {}
            for sekolah, nama_tim, gid, kode_r, members in teams_2025:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO kelompok_peserta
                        (id_lomba, nama_sekolah, nama_kelompok, grup_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (id_l2025, sekolah, nama_tim, gid),
                )
                id_kel = cur.execute(
                    "SELECT id_kelompok FROM kelompok_peserta WHERE nama_kelompok = ?",
                    (nama_tim,),
                ).fetchone()["id_kelompok"]
                t25_ids[nama_tim] = id_kel

                for idx, (nomor, nama, email, jk, kelas) in enumerate(members, start=1):
                    cur.execute(
                        """
                        INSERT OR IGNORE INTO peserta_komet
                            (id_kelompok, nama_lengkap, email, jenis_kelamin, kelas)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (id_kel, nama, email, jk, kelas),
                    )
                    id_pes = cur.execute(
                        "SELECT id_peserta FROM peserta_komet WHERE email = ?", (email,)
                    ).fetchone()["id_peserta"]

                    cur.execute(
                        """
                        INSERT OR IGNORE INTO nomor_peserta
                            (id_peserta, id_lomba, nomor_peserta, grup_id, tanggal_terbit)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (id_pes, id_l2025, nomor, gid, "2025-08-04"),
                    )
                    id_nom = cur.execute(
                        "SELECT id_nomor FROM nomor_peserta WHERE nomor_peserta = ?", (nomor,)
                    ).fetchone()["id_nomor"]

                    cur.execute(
                        """
                        INSERT OR IGNORE INTO pembagian_ruangan
                            (id_ruangan, id_nomor, posisi_duduk)
                        VALUES (?, ?, ?)
                        """,
                        (r25_map[kode_r], id_nom, idx),
                    )
                    id_pemb = cur.execute(
                        "SELECT id_pembagian FROM pembagian_ruangan WHERE id_nomor = ?", (id_nom,)
                    ).fetchone()["id_pembagian"]

                    cur.execute(
                        """
                        INSERT OR IGNORE INTO kehadiran_peserta
                            (id_pembagian, status_kehadiran, catatan_kehadiran)
                        VALUES (?, ?, ?)
                        """,
                        (id_pemb, "Hadir", "Hadir tepat waktu (arsip 2025)"),
                    )

            # Pendaftaran arsip 2025
            for idx, (nama_tim, id_kel) in enumerate(t25_ids.items(), start=1):
                cur.execute(
                    """
                    INSERT OR IGNORE INTO pendaftaran
                        (id_lomba, id_kelompok, kode_pendaftaran, tanggal_daftar, status_pendaftaran, catatan)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        id_l2025, id_kel, f"REG-2025-{idx:03d}",
                        f"2025-07-{10 + idx:02d}", "Terverifikasi", "Berkas lengkap (arsip)"
                    ),
                )

            # Jadwal arsip 2025
            if cur.execute("SELECT COUNT(*) FROM jadwal WHERE id_lomba = ?", (id_l2025,)).fetchone()[0] == 0:
                cur.executemany(
                    """
                    INSERT INTO jadwal
                        (id_lomba, id_ruangan, nama_kegiatan, tanggal, waktu_mulai, waktu_selesai, lokasi, keterangan)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (id_l2025, r25_map["R25-01"], "Babak Penyisihan KOMET 2025", "2025-08-16", "08:30", "11:00", "Zoom Room 1 & 2", "Arsip pelaksanaan 2025"),
                        (id_l2025, None, "Pengumuman Juara KOMET 2025", "2025-08-23", "13:00", "15:00", "Aula Utama & Livestream", "Arsip awarding 2025"),
                    ],
                )

            # Juri arsip 2025
            for kode_j, nama_j, inst, email_j, hp, bidang in [
                ("JR25-01", "Dr. Hendra Wijaya", "Universitas Matematika Nusantara", "hendra.juri25@example.test", "081200002501", "Aljabar & Kombinatorika"),
                ("JR25-02", "Siti Rahmadani, M.Si", "Institut Sains Bandung", "siti.juri25@example.test", "081200002502", "Geometri & Teori Bilangan"),
            ]:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO juri
                        (id_lomba, kode_juri, nama_juri, instansi, email, no_hp, bidang_keahlian)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2025, kode_j, nama_j, inst, email_j, hp, bidang),
                )
            j25_ids = [
                r["id_juri"]
                for r in cur.execute("SELECT id_juri FROM juri WHERE id_lomba = ? ORDER BY kode_juri", (id_l2025,)).fetchall()
            ]

            # Kriteria arsip 2025
            for kode_k, nama_k, bobot, maks, desk in [
                ("KR25-01", "Ketepatan Jawaban", 50, 100, "Kebenaran hasil akhir soal."),
                ("KR25-02", "Strategi & Pembuktian", 30, 100, "Kelogisan alur penyelesaian."),
                ("KR25-03", "Kerapian Solusi", 20, 100, "Sistematika penulisan jawaban."),
            ]:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO kriteria_penilaian
                        (id_lomba, kode_kriteria, nama_kriteria, bobot, nilai_maks, deskripsi)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2025, kode_k, nama_k, bobot, maks, desk),
                )
            k25_ids = [
                r["id_kriteria"]
                for r in cur.execute("SELECT id_kriteria FROM kriteria_penilaian WHERE id_lomba = ? ORDER BY kode_kriteria", (id_l2025,)).fetchall()
            ]

            # Nilai arsip 2025
            scores_2025 = {
                "SMA Pelita Karya A": [(92, 88, 90), (94, 90, 86)],
                "MAN Cipta Utama A": [(85, 84, 82), (83, 86, 85)],
                "SMAS Garuda Muda A": [(78, 76, 80), (80, 74, 78)],
            }
            for tim_name, judge_scores in scores_2025.items():
                id_kel = t25_ids[tim_name]
                for j_idx, sc_tuple in enumerate(judge_scores):
                    for k_idx, val in enumerate(sc_tuple):
                        cur.execute(
                            """
                            INSERT OR IGNORE INTO penilaian
                                (id_lomba, id_kelompok, id_juri, id_kriteria, nilai, catatan)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (id_l2025, id_kel, j25_ids[j_idx], k25_ids[k_idx], val, "Penilaian arsip 2025"),
                        )

        # ------------------------------------------------------------------
        # 2. Lengkapi tabel baru untuk KOMET-2026 (data yang sudah ada utuh!)
        # ------------------------------------------------------------------
        l2026 = cur.execute(
            "SELECT id_lomba FROM lomba WHERE kode_lomba = ?", ("KOMET-2026",)
        ).fetchone()
        if l2026:
            id_l2026 = l2026["id_lomba"]
            teams_2026 = cur.execute(
                "SELECT id_kelompok, nama_kelompok FROM kelompok_peserta WHERE id_lomba = ? ORDER BY id_kelompok",
                (id_l2026,),
            ).fetchall()

            # Pendaftaran untuk 5 tim yang sudah ada
            status_map_2026 = {
                "SMA Nusantara Cendekia A": ("Terverifikasi", "2026-07-12", "Administrasi dan kartu pelajar valid"),
                "SMA Nusantara Cendekia B": ("Terverifikasi", "2026-07-13", "Administrasi dan kartu pelajar valid"),
                "MAN Harapan Bangsa A": ("Terverifikasi", "2026-07-15", "Terverifikasi; 1 anggota mengundurkan diri H-1"),
                "SMAS Bintang Timur A": ("Terverifikasi", "2026-07-18", "Administrasi valid; 1 anggota izin sakit"),
                "SMA Cahaya Mandiri A": ("Menunggu", "2026-07-22", "Menunggu verifikasi ulang kehadiran anggota"),
            }
            for idx, team in enumerate(teams_2026, start=1):
                st, tgl, note = status_map_2026.get(
                    team["nama_kelompok"], ("Terverifikasi", f"2026-07-{10 + idx:02d}", "Terdaftar")
                )
                cur.execute(
                    """
                    INSERT OR IGNORE INTO pendaftaran
                        (id_lomba, id_kelompok, kode_pendaftaran, tanggal_daftar, status_pendaftaran, catatan)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2026, team["id_kelompok"], f"REG-2026-{idx:03d}", tgl, st, note),
                )

            # Jadwal KOMET 2026 (jika belum ada)
            if cur.execute("SELECT COUNT(*) FROM jadwal WHERE id_lomba = ?", (id_l2026,)).fetchone()[0] == 0:
                r26_map = {
                    row["kode_ruangan"]: row["id_ruangan"]
                    for row in cur.execute(
                        "SELECT kode_ruangan, id_ruangan FROM ruangan WHERE id_lomba = ?", (id_l2026,)
                    ).fetchall()
                }
                cur.executemany(
                    """
                    INSERT INTO jadwal
                        (id_lomba, id_ruangan, nama_kegiatan, tanggal, waktu_mulai, waktu_selesai, lokasi, keterangan)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (id_l2026, None, "Technical Meeting & Uji Coba Zoom", "2026-08-12", "09:00", "11:00", "Zoom Utama", "Wajib diikuti seluruh perwakilan tim"),
                        (id_l2026, r26_map.get("R-01"), "Penyisihan Sesi 1 (Room 1)", "2026-08-16", "08:00", "10:30", "Zoom Room 1", "Peserta wajib menampilkan meja kerja"),
                        (id_l2026, r26_map.get("R-02"), "Penyisihan Sesi 1 (Room 2 & 3)", "2026-08-16", "08:00", "10:30", "Zoom Room 2 & 3", "Diawasi pengawas ruang masing-masing"),
                        (id_l2026, None, "Babak Final & Pengumuman Juara", "2026-08-22", "13:00", "16:00", "Auditorium & Livestream", "Penentuan Juara 1, 2, dan 3"),
                    ],
                )

            # Data Juri KOMET 2026
            juri_2026 = [
                ("JR26-01", "Prof. Budi Santoso", "Institut Matematika Indonesia", "budi.juri26@example.test", "081300002601", "Aljabar & Analisis"),
                ("JR26-02", "Dr. Maya Puspita", "Universitas Pendidikan Sains", "maya.juri26@example.test", "081300002602", "Kombinatorika & Peluang"),
                ("JR26-03", "Rizky Kurnia, M.Si", "Akademi Olimpiade Nusantara", "rizky.juri26@example.test", "081300002603", "Geometri & Teori Bilangan"),
            ]
            for j in juri_2026:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO juri
                        (id_lomba, kode_juri, nama_juri, instansi, email, no_hp, bidang_keahlian)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2026, *j),
                )

            # Kriteria Penilaian KOMET 2026 (total bobot = 100%)
            kriteria_2026 = [
                ("KR26-01", "Ketepatan Jawaban", 40, 100, "Kebenaran hasil akhir perhitungan dan pembuktian."),
                ("KR26-02", "Strategi & Logika", 30, 100, "Ketepatan pemilihan metode penyelesaian masalah."),
                ("KR26-03", "Kerapian Langkah", 15, 100, "Kejelasan dan sistematika penulisan solusi."),
                ("KR26-04", "Kerjasama & Etika Tim", 15, 100, "Komunikasi, disiplin, dan kepatuhan tata tertib."),
            ]
            for k in kriteria_2026:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO kriteria_penilaian
                        (id_lomba, kode_kriteria, nama_kriteria, bobot, nilai_maks, deskripsi)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (id_l2026, *k),
                )

            # Penilaian KOMET 2026 (3 juri x 4 kriteria x 5 tim = 60 entri)
            j26_ids = [
                r["id_juri"]
                for r in cur.execute("SELECT id_juri FROM juri WHERE id_lomba = ? ORDER BY kode_juri", (id_l2026,)).fetchall()
            ]
            k26_ids = [
                r["id_kriteria"]
                for r in cur.execute("SELECT id_kriteria FROM kriteria_penilaian WHERE id_lomba = ? ORDER BY kode_kriteria", (id_l2026,)).fetchall()
            ]
            if cur.execute("SELECT COUNT(*) FROM penilaian WHERE id_lomba = ?", (id_l2026,)).fetchone()[0] == 0:
                score_matrix_2026 = {
                    "SMA Nusantara Cendekia A": [
                        (95, 92, 90, 94),
                        (93, 94, 88, 92),
                        (96, 91, 92, 95),
                    ],
                    "SMA Nusantara Cendekia B": [
                        (90, 88, 86, 85),
                        (92, 87, 89, 84),
                        (88, 90, 84, 86),
                    ],
                    "SMAS Bintang Timur A": [
                        (86, 84, 85, 88),
                        (84, 86, 82, 87),
                        (88, 83, 84, 85),
                    ],
                    "MAN Harapan Bangsa A": [
                        (88, 85, 82, 78),
                        (86, 84, 80, 76),
                        (89, 82, 84, 79),
                    ],
                    "SMA Cahaya Mandiri A": [
                        (76, 74, 78, 80),
                        (78, 72, 75, 79),
                        (74, 75, 77, 78),
                    ],
                }
                for team in teams_2026:
                    t_scores = score_matrix_2026.get(team["nama_kelompok"])
                    if not t_scores:
                        continue
                    for j_idx, row_vals in enumerate(t_scores):
                        if j_idx >= len(j26_ids):
                            break
                        for k_idx, val in enumerate(row_vals):
                            if k_idx >= len(k26_ids):
                                break
                            cur.execute(
                                """
                                INSERT OR IGNORE INTO penilaian
                                    (id_lomba, id_kelompok, id_juri, id_kriteria, nilai, catatan)
                                VALUES (?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    id_l2026,
                                    team["id_kelompok"],
                                    j26_ids[j_idx],
                                    k26_ids[k_idx],
                                    val,
                                    "Evaluasi babak penyisihan KOMET 2026",
                                ),
                            )

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    migrate_and_seed()
    conn = get_connection()
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    print("Migrasi aman selesai! foreign_key_check:", fk)
    for (name,) in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ):
        cnt = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        print(f"  - {name:<22}: {cnt} baris")
    conn.close()
