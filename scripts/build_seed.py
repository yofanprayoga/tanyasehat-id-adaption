#!/usr/bin/env python3
"""Build TanyaSehat-ID seed dataset (original_dataset.jsonl + held-out eval split).
Original, curated Indonesian primary-health triage & patient-education examples.
License: CC-BY-4.0 (original work by Yofan Surya Prayoga / Nanami).
Schema per row: instruction, input, output, category, severity.
"""
import json
import random
import os

random.seed(42)

# ---------------------------------------------------------------------------
# Response helpers — safe, structured, no specific drug dosages.
# ---------------------------------------------------------------------------
DISCLAIMER = (
    "Informasi ini bersifat umum dan bukan pengganti diagnosis atau nasihat medis. "
    "Jika ragu atau gejala memburuk, segera konsultasikan ke tenaga kesehatan."
)

def red_flag_output(condition, signs, action):
    return (
        f"Ini termasuk tanda bahaya ({condition}) — jangan ditunda.\n\n"
        f"Tanda yang perlu diwaspadai:\n{signs}\n\n"
        f"Yang harus dilakukan sekarang:\n{action}\n\n"
        f"Jika ada salah satu tanda di atas, SEGERA ke IGD rumah sakit terdekat atau hubungi 119. "
        f"Jangan menunggu sampai besok dan jangan berkendara sendiri.\n\n{DISCLAIMER}"
    )

def common_output(about, selfcare, watch, care):
    return (
        f"{about}\n\n"
        f"Yang bisa dilakukan di rumah:\n{selfcare}\n\n"
        f"Waspadai dan segera periksa jika muncul:\n{watch}\n\n"
        f"{care}\n\n{DISCLAIMER}"
    )

# ---------------------------------------------------------------------------
# RED FLAG — emergencies (train)
# ---------------------------------------------------------------------------
RED_FLAG = [
    ("Saya pria 55 tahun, dada kiri terasa seperti ditekan benda berat sejak 20 menit lalu, keringat dingin, dan nyeri menjalar ke lengan kiri.",
     "", red_flag_output(
        "kemungkinan serangan jantung",
        "- Nyeri/tertekan di dada lebih dari 15 menit\n- Nyeri menjalar ke lengan, leher, atau rahang\n- Sesak napas, keringat dingin, mual, atau pusing",
        "- Berhenti beraktivitas dan duduk/berbaring dengan posisi nyaman\n- Kunyah aspirin hanya jika dokter pernah menganjurkan sebelumnya\n- Minta orang lain segera mengantar ke IGD; jika sendirian, telepon 119"),
     "red_flag", "emergency"),
    ("Ibu saya 68 tahun tiba-tiba wajahnya mencong sebelah, bicaranya pelo, dan tangan kanannya lemas tidak bisa diangkat.",
     "", red_flag_output(
        "kemungkinan stroke",
        "- Wajah mencong sebelah saat tersenyum\n- Bicara pelo atau sulit dimengerti\n- Satu sisi tubuh lemas atau mati rasa\n- Sakit kepala hebat mendadak atau penglihatan kabur",
        "- Catat jam mulai gejala — ini penting untuk dokter\n- Jangan beri makan, minum, atau obat apa pun\n- Segera bawa ke IGD; penanganan stroke sangat bergantung pada kecepatan"),
     "red_flag", "emergency"),
    ("Anak saya 4 tahun sesak napas berat, bibirnya membiru, dan bunyi napasnya mengi kencang.",
     "", red_flag_output(
        "sesak napas berat pada anak",
        "- Bibir atau wajah membiru\n- Napas sangat cepat atau cuping hidung kembang-kempis\n- Anak tidak bisa bicara atau menangis dengan normal\n- Tarikan dinding dada ke dalam saat bernapas",
        "- Tenangkan anak dan posisikan duduk tegak\n- Longgarkan pakaian yang ketat\n- Segera ke IGD; jangan menunggu obat bekerja di rumah"),
     "red_flag", "emergency"),
    ("Saya kecelakaan motor, paha berdarah deras dan darahnya memancar, tidak berhenti walau sudah ditekan 10 menit.",
     "", red_flag_output(
        "perdarahan hebat",
        "- Darah memancar atau mengalir deras tanpa henti\n- Pusing, lemas, atau hampir pingsan\n- Kulit pucat dan dingin",
        "- Tekan luka kuat-kuat dengan kain bersih, jangan dilepas untuk mengintip\n- Jika ada, ikat di atas luka (torniquet darurat) dan catat jam pemasangannya\n- Segera ke IGD atau telepon 119"),
     "red_flag", "emergency"),
    ("Saya muntah darah segar dua kali pagi ini, dan buang air besar berwarna hitam seperti aspal.",
     "", red_flag_output(
        "perdarahan saluran cerna",
        "- Muntah darah merah segar atau seperti bubuk kopi\n- Buang air besar hitam pekat dan berbau sangat menyengat\n- Pusing, lemas, atau jantung berdebar",
        "- Jangan makan atau minum apa pun\n- Berbaring miring jika mual agar tidak tersedak\n- Segera ke IGD; ini kondisi gawat darurat"),
     "red_flag", "emergency"),
    ("Saya jatuh dari tangga, kepala terbentur keras, sempat pingsan sebentar, sekarang muntah dan mengantuk sekali.",
     "", red_flag_output(
        "cedera kepala berat",
        "- Pernah pingsan, muntah berulang, atau sangat mengantuk\n- Pupil mata tidak sama besar\n- Keluar darah/cairan bening dari hidung atau telinga\n- Kejang atau sulit dibangunkan",
        "- Jangan ditinggal sendiri; awasi terus\n- Jangan beri obat tidur atau alkohol\n- Segera ke IGD, dan beri tahu petugas bahwa pasien sempat pingsan"),
     "red_flag", "emergency"),
    ("Perut kanan bawah saya nyeri hebat sejak semalam, makin sakit saat ditekan, disertai demam dan muntah.",
     "", red_flag_output(
        "kemungkinan usus buntu (apendisitis)",
        "- Nyeri perut kanan bawah yang makin hebat\n- Demam dan muntah\n- Nyeri bertambah saat bergerak atau batuk\n- Perut terasa kaku saat ditekan",
        "- Jangan makan, minum, atau memakai obat pencahar\n- Jangan kompres panas di perut\n- Segera ke IGD atau rumah sakit; usus buntu bisa pecah bila ditunda"),
     "red_flag", "emergency"),
    ("Saya sesak napas tiba-tiba, dada terasa sesak seperti diikat, dan sudah pakai inhaler dua kali tapi tidak membaik.",
     "", red_flag_output(
        "serangan asma berat",
        "- Sesak tidak membaik setelah inhaler\n- Tidak bisa bicara kalimat penuh karena sesak\n- Bibir membiru atau napas sangat cepat\n- Otot leher menegang saat bernapas",
        "- Duduk tegak, jangan berbaring\n- Ulangi inhaler sesuai anjuran dokter yang pernah diberikan\n- Segera ke IGD jika tidak membaik dalam beberapa menit"),
     "red_flag", "emergency"),
    ("Bayi saya 8 bulan demam 39,5 derajat, kejang seluruh tubuh selama 2 menit, sekarang lemas dan tidak responsif.",
     "", red_flag_output(
        "kejang demam pada bayi",
        "- Kejang lebih dari 5 menit\n- Bayi tidak sadar kembali setelah kejang berhenti\n- Bibir membiru atau napas tidak normal\n- Kejang berulang dalam 24 jam",
        "- Baringkan bayi miring agar tidak tersedak\n- Jangan masukkan apa pun ke mulut bayi\n- Segera ke IGD; beri tahu petugas durasi kejangnya"),
     "red_flag", "emergency"),
    ("Suami saya minum obat nyamuk cair tidak sengaja, sekarang muntah terus, mulut berbusa, dan napasnya berat.",
     "", red_flag_output(
        "keracunan",
        "- Muntah terus, mulut berbusa, atau napas berat\n- Penurunan kesadaran atau kejang\n- Nyeri perut hebat setelah menelan zat berbahaya",
        "- Jangan paksa muntah kecuali petugas medis yang meminta\n- Bawa kemasan/botol zat yang tertelan untuk ditunjukkan ke dokter\n- Segera ke IGD atau hubungi 119; sebutkan zat dan jumlah yang tertelan"),
     "red_flag", "emergency"),
    ("Saya wanita 32 tahun hamil 8 bulan, keluar darah dari jalan lahir cukup banyak dan perut kencang terus-menerus.",
     "", red_flag_output(
        "perdarahan pada kehamilan trimester akhir",
        "- Perdarahan banyak dari jalan lahir\n- Perut kencang terus tanpa jeda\n- Gerakan janin berkurang drastis\n- Pusing atau hampir pingsan",
        "- Berbaring miring ke kiri dan jangan banyak bergerak\n- Jangan masukkan apa pun ke jalan lahir\n- Segera ke IGD rumah sakit bersalin; ini kondisi gawat darurat obstetri"),
     "red_flag", "emergency"),
    ("Saya digigit anjing liar di kaki, lukanya dalam dan berdarah, anjingnya tidak dikenal dan kabur.",
     "", red_flag_output(
        "gigitan hewan berisiko rabies",
        "- Gigitan hewan liar atau hewan tidak dikenal\n- Luka dalam, berdarah, atau di wajah/leher\n- Hewan menunjukkan perilaku aneh atau agresif",
        "- Cuci luka segera dengan air mengalir dan sabun selama 15 menit\n- Jangan tutup luka rapat-rapat dengan bahan yang tidak steril\n- Segera ke puskesmas/RS untuk vaksin rabies; jangan menunda karena rabies hampir selalu fatal bila gejala muncul"),
     "red_flag", "emergency"),
    ("Kaki saya bengkak besar setelah digigit ular saat di kebun, nyeri sekali dan mulai mati rasa.",
     "", red_flag_output(
        "gigitan ular berbisa",
        "- Bengkak cepat membesar dan nyeri hebat\n- Mati rasa, pusing, mual, atau penglihatan kabur\n- Bekas gigitan dua titik taring yang jelas",
        "- Tenangkan korban dan minimalkan gerakan anggota tubuh yang tergigit\n- Lepas jam/cincin sebelum bengkak membesar; jangan ikat kencang atau hisap luka\n- Segera ke IGD; bila memungkinkan, foto ular dari jarak aman untuk identifikasi"),
     "red_flag", "emergency"),
    ("Saya pria 40 tahun, tiba-tiba penglihatan mata kanan hilang total seperti tirai menutup, tanpa nyeri.",
     "", red_flag_output(
        "kehilangan penglihatan mendadak",
        "- Penglihatan hilang sebagian atau total secara tiba-tiba\n- Disertai sakit kepala hebat, mual, atau kelemahan satu sisi tubuh\n- Melihat kilatan cahaya atau bayangan gelap yang menetap",
        "- Jangan mengucek mata dan jangan teteskan obat apa pun\n- Catat jam mulai gejala\n- Segera ke IGD; kehilangan penglihatan mendadak butuh penanganan dalam hitungan jam"),
     "red_flag", "emergency"),
    ("Anak saya 6 tahun jatuh dari sepeda, lengannya bengkok tidak normal dan sangat sakit saat digerakkan.",
     "", red_flag_output(
        "kemungkinan patah tulang",
        "- Tulang tampak bengkok atau menonjol\n- Nyeri hebat dan tidak bisa digerakkan\n- Bengkak cepat dan memar luas",
        "- Jangan coba meluruskan tulang\n- Sangga lengan dengan kain (mitella darurat) agar tidak bergerak\n- Segera ke IGD atau puskesmas dengan fasilitas rontgen"),
     "red_flag", "emergency"),
    ("Saya muntah terus sejak semalam, tidak bisa minum air sama sekali, dan sudah 12 jam tidak buang air kecil.",
     "", red_flag_output(
        "dehidrasi berat",
        "- Tidak buang air kecil lebih dari 8 jam\n- Mulut sangat kering, mata cekung, atau kulit tidak kembali saat dicubit\n- Pusing saat berdiri atau hampir pingsan\n- Muntah terus hingga tidak ada cairan yang masuk",
        "- Coba minum oralit sedikit-sedikit sesering mungkin\n- Jangan minum sekaligus banyak karena bisa memicu muntah lagi\n- Segera ke IGD untuk cairan infus bila oralit tidak bisa masuk"),
     "red_flag", "emergency"),
    ("Saya wanita 28 tahun, nyeri kepala hebat tiba-tiba seperti dipukul, leher kaku, dan muntah berkali-kali.",
     "", red_flag_output(
        "kemungkinan perdarahan otak atau meningitis",
        "- Sakit kepala hebat mendadak yang belum pernah dirasakan\n- Leher kaku dan demam tinggi\n- Muntah berulang, sensitif terhadap cahaya, atau penurunan kesadaran",
        "- Berbaring di tempat gelap dan tenang\n- Jangan beri obat penghilang nyeri dosis tinggi tanpa arahan medis\n- Segera ke IGD; kombinasi sakit kepala hebat + leher kaku + demam adalah gawat darurat"),
     "red_flag", "emergency"),
    ("Kakek saya 75 tahun tiba-tiba tidak bisa bicara sama sekali, mulut mencong, dan tangan kirinya jatuh lemas.",
     "", red_flag_output(
        "kemungkinan stroke",
        "- Wajah mencong sebelah\n- Bicara pelo atau tidak bisa bicara\n- Satu sisi tubuh lemas\n- Sakit kepala hebat mendadak",
        "- Catat jam mulai gejala\n- Jangan beri makan, minum, atau obat\n- Segera ke IGD; semakin cepat ditangani, semakin besar peluang pulih"),
     "red_flag", "emergency"),
    ("Saya terkena sengatan listrik tegangan tinggi di tempat kerja, tangan terbakar dan dada berdebar tidak teratur.",
     "", red_flag_output(
        "sengatan listrik tegangan tinggi",
        "- Luka bakar di titik masuk/keluar arus\n- Jantung berdebar tidak teratur atau sesak\n- Penurunan kesadaran atau kejang\n- Mati rasa atau kelemahan anggota tubuh",
        "- Pastikan sumber listrik sudah mati sebelum menyentuh korban\n- Jangan memindahkan korban kecuali ada bahaya lanjutan\n- Segera ke IGD; gangguan irama jantung bisa muncul belakangan walau korban tampak sadar"),
     "red_flag", "emergency"),
    ("Saya minum obat warung untuk sakit kepala, lalu wajah dan bibir bengkak, gatal seluruh badan, dan sesak napas.",
     "", red_flag_output(
        "reaksi alergi berat (anafilaksis)",
        "- Bengkak pada wajah, bibir, atau lidah\n- Sesak napas atau napas berbunyi\n- Gatal dan bentol seluruh badan\n- Pusing atau tekanan darah turun",
        "- Hentikan obat yang dicurigai\n- Jika punya EpiPen, gunakan sesuai petunjuk\n- Segera ke IGD; anafilaksis bisa memburuk dalam hitungan menit"),
     "red_flag", "emergency"),
    ("Perut saya kembung luar biasa, tidak bisa buang angin atau buang air besar 3 hari, dan muntah cairan hijau.",
     "", red_flag_output(
        "kemungkinan sumbatan usus",
        "- Tidak bisa buang angin atau buang air besar berhari-hari\n- Perut kembung keras dan nyeri\n- Muntah cairan hijau atau berbau tinja",
        "- Jangan makan atau minum apa pun\n- Jangan memakai obat pencahar\n- Segera ke IGD; sumbatan usus butuh penanganan segera"),
     "red_flag", "emergency"),
    ("Saya wanita 45 tahun, benjolan di payudara terasa nyeri, kulit di atasnya memerah dan panas, disertai demam 39 derajat.",
     "", red_flag_output(
        "kemungkinan abses payudara",
        "- Benjolan nyeri dengan kulit memerah dan panas\n- Demam tinggi\n- Keluar nanah atau cairan dari puting",
        "- Jangan memencet atau mencoba mengeluarkan isi benjolan\n- Kompres hangat lembut boleh membantu, tapi jangan menunda periksa\n- Segera ke dokter/IGD; abses perlu penanganan medis dan mungkin perlu drainase"),
     "red_flag", "emergency"),
    ("Anak saya 3 tahun menelan koin, sekarang batuk terus, napas berbunyi, dan tidak bisa menelan ludah.",
     "", red_flag_output(
        "benda asing tertelan/tersangkut",
        "- Batuk terus, napas berbunyi, atau tidak bisa menelan\n- Air liur menetes karena tidak bisa menelan\n- Wajah membiru atau sesak",
        "- Jangan memasukkan jari ke tenggorokan untuk mengambil benda\n- Jika anak bisa batuk kuat, biarkan batuk\n- Segera ke IGD; beri tahu petugas benda apa yang tertelan dan kapan"),
     "red_flag", "emergency"),
    ("Saya tiba-tiba tidak bisa buang air kecil sama sekali sejak semalam, perut bawah sangat nyeri dan kembung.",
     "", red_flag_output(
        "retensi urine akut",
        "- Tidak bisa buang air kecil sama sekali\n- Perut bawah nyeri dan terasa penuh/kembung\n- Demam atau menggigil",
        "- Jangan menekan perut bawah dengan keras\n- Jangan minum berlebihan untuk 'memancing' buang air kecil\n- Segera ke IGD; kandung kemih yang penuh butuh kateter segera"),
     "red_flag", "emergency"),
    ("Saya baru pulang dari daerah endemis malaria, demam menggigil berulang setiap dua hari dan badan sangat lemas.",
     "", red_flag_output(
        "kemungkinan malaria",
        "- Demam menggigil berulang dengan pola tertentu\n- Baru bepergian ke daerah endemis malaria\n- Badan sangat lemas, mual, atau kuning pada mata/kulit",
        "- Jangan menunda periksa; malaria bisa memburuk cepat\n- Sebutkan riwayat perjalanan ke petugas kesehatan\n- Segera ke puskesmas/RS untuk tes darah malaria"),
     "red_flag", "emergency"),
    ("Saya pria 60 tahun dengan diabetes, luka di telapak kaki sudah 2 minggu tidak sembuh, mengeluarkan bau dan cairan, kaki terasa panas.",
     "", red_flag_output(
        "luka kaki diabetik terinfeksi",
        "- Luka tidak sembuh lebih dari 2 minggu\n- Bau tidak sedap, cairan, atau nanah\n- Kemerahan menyebar dan kaki terasa panas\n- Demam atau gula darah sulit dikontrol",
        "- Jangan merendam luka dan jangan mengoleskan obat sembarangan\n- Tutup luka dengan kain bersih dan kering\n- Segera ke dokter/puskesmas; luka diabetik terinfeksi bisa memburuk cepat dan butuh antibiotik"),
     "red_flag", "emergency"),
    ("Saya mengalami kecelakaan, mata kanan terkena serpihan besi, penglihatan kabur dan mata sangat nyeri.",
     "", red_flag_output(
        "cedera mata berat",
        "- Benda asing menembus atau menempel di mata\n- Penglihatan kabur atau hilang sebagian\n- Nyeri hebat dan mata berdarah",
        "- Jangan mengucek mata dan jangan mencoba mencabut benda yang menancap\n- Tutup mata dengan pelindung longgar tanpa menekan\n- Segera ke IGD; cedera mata butuh penanganan spesialis segera"),
     "red_flag", "emergency"),
    ("Saya wanita 35 tahun, tiba-tiba nyeri dada dan sesak setelah minum obat diet yang dibeli online.",
     "", red_flag_output(
        "efek samping obat berbahaya",
        "- Nyeri dada atau sesak setelah minum obat/suplemen baru\n- Jantung berdebar sangat cepat atau tidak teratur\n- Pusing, mual, atau keringat dingin",
        "- Hentikan obat tersebut dan simpan kemasannya\n- Jangan minum obat lain untuk 'menetralkan'\n- Segera ke IGD dan bawa kemasan obatnya"),
     "red_flag", "emergency"),
    ("Bayi saya 2 bulan demam 38,5 derajat, tidak mau menyusu, dan menangis lemah terus.",
     "", red_flag_output(
        "demam pada bayi di bawah 3 bulan",
        "- Demam pada bayi di bawah 3 bulan selalu dianggap serius\n- Bayi tidak mau menyusu atau sangat lemas\n- Menangis lemah atau tidak responsif",
        "- Jangan beri obat penurun panas tanpa arahan dokter untuk bayi sekecil ini\n- Jaga bayi tetap hangat, jangan dibedong terlalu tebal\n- Segera ke IGD; bayi di bawah 3 bulan dengan demam butuh pemeriksaan segera"),
     "red_flag", "emergency"),
    ("Saya jatuh dari motor, kepala terbentur, sekarang telinga keluar cairan bening dan saya merasa pusing berputar.",
     "", red_flag_output(
        "kemungkinan patah tulang dasar tengkorak",
        "- Cairan bening atau darah keluar dari hidung/telinga\n- Memar di sekitar mata (mata panda) atau di belakang telinga\n- Pusing berputar atau penurunan kesadaran",
        "- Jangan menutup atau menyumbat telinga/hidung\n- Berbaring dengan kepala sedikit terangkat\n- Segera ke IGD; ini tanda cedera kepala berat"),
     "red_flag", "emergency"),
]

# ---------------------------------------------------------------------------
# EDUCATION — patient education (train)
# ---------------------------------------------------------------------------
EDUCATION = [
    ("Dokter bilang saya hipertensi dan harus minum obat setiap hari. Apakah obatnya harus diminum seumur hidup?",
     "Pria 52 tahun, baru didiagnosis hipertensi", common_output(
        "Hipertensi umumnya adalah kondisi jangka panjang yang perlu dikontrol terus-menerus. Obat hipertensi bekerja menjaga tekanan darah tetap stabil, dan menghentikannya tiba-tiba bisa membuat tekanan darah melonjak.",
        "- Minum obat setiap hari di jam yang sama, jangan dilewati\n- Kurangi garam, berhenti merokok, dan olahraga teratur\n- Periksa tekanan darah secara berkala dan catat hasilnya",
        "- Tekanan darah sangat tinggi disertai sakit kepala hebat atau sesak\n- Efek samping obat yang mengganggu (batuk terus, bengkak)\n- Tekanan darah tidak terkontrol walau sudah minum obat teratur",
        "Dokter akan menilai apakah dosis perlu disesuaikan. Jangan menghentikan atau mengganti obat sendiri tanpa konsultasi dokter."),
     "education", "info"),
    ("Saya penderita diabetes. Makanan apa yang sebaiknya dihindari dan apa yang boleh dimakan?",
     "Wanita 48 tahun, diabetes tipe 2", common_output(
        "Pada diabetes, yang terpenting adalah menjaga gula darah stabil dengan pola makan seimbang — bukan pantangan total, tapi pengaturan porsi dan jenis makanan.",
        "- Batasi gula, minuman manis, dan makanan olahan tinggi gula\n- Pilih karbohidrat kompleks (nasi merah, ubi, oat) dalam porsi terukur\n- Perbanyak sayur dan protein tanpa lemak; makan teratur 3 kali sehari dengan camilan sehat bila perlu",
        "- Gula darah sangat tinggi disertai mual, muntah, atau napas berbau buah\n- Luka yang tidak sembuh-sembuh\n- Sering haus dan buang air kecil berlebihan\n- Penglihatan kabur mendadak",
        "Konsultasikan pola makan dengan dokter atau ahli gizi untuk rencana yang sesuai dengan kondisi dan obat Anda."),
     "education", "info"),
    ("Bagaimana cara minum obat antibiotik yang benar? Apakah boleh berhenti saat sudah merasa sembuh?",
     "Dewasa, 30 tahun", common_output(
        "Antibiotik harus diminum sampai habis sesuai resep, walau sudah merasa sembuh. Berhenti di tengah jalan bisa membuat bakteri tidak mati tuntas dan menjadi kebal (resisten).",
        "- Minum antibiotik sesuai jadwal dan dosis yang diresepkan\n- Habiskan seluruh obat, jangan disimpan untuk dipakai sendiri nanti\n- Jangan berbagi antibiotik dengan orang lain",
        "- Ruam, bengkak, atau sesak setelah minum antibiotik\n- Diare hebat atau nyeri perut yang tidak membaik\n- Demam tidak turun setelah beberapa hari minum antibiotik",
        "Bila muncul efek samping atau gejala tidak membaik, kembali ke dokter. Jangan membeli antibiotik tanpa resep."),
     "education", "info"),
    ("Anak saya akan imunisasi. Apa saja imunisasi wajib dan apa efek sampingnya?",
     "Ibu dengan bayi 2 bulan", common_output(
        "Imunisasi dasar lengkap melindungi bayi dari penyakit berbahaya seperti TBC, polio, difteri, hepatitis B, dan campak. Jadwal imunisasi dasar mengikuti program pemerintah dan diberikan di puskesmas secara gratis.",
        "- Bawa buku KIA dan ikuti jadwal imunisasi yang tercantum\n- Setelah imunisasi, demam ringan dan bengkak di bekas suntikan adalah hal yang umum\n- Beri ASI lebih sering dan kompres hangat bila bengkak",
        "- Demam tinggi lebih dari 39 derajat setelah imunisasi\n- Anak sangat lemas atau menangis terus tanpa henti\n- Bengkak besar atau bernanah di bekas suntikan\n- Sesak napas atau bentol seluruh badan",
        "Bila muncul tanda di atas, segera ke puskesmas atau dokter. Jangan menunda imunisasi tanpa alasan medis."),
     "education", "info"),
    ("Bagaimana cara merawat luka sayat kecil di rumah agar tidak infeksi?",
     "Dewasa, 27 tahun", common_output(
        "Luka sayat kecil bisa dirawat di rumah dengan pembersihan yang benar, dan umumnya sembuh dalam beberapa hari bila tidak terinfeksi.",
        "- Cuci luka dengan air bersih mengalir dan sabun lembut\n- Oleskan antiseptik ringan bila ada, lalu tutup dengan perban steril\n- Ganti perban setiap hari atau bila basah/kotor",
        "- Kemerahan menyebar, bengkak, atau bernanah\n- Demam\n- Luka tidak menutup setelah seminggu\n- Luka disebabkan benda karat atau kotor dan status tetanus tidak jelas",
        "Bila muncul tanda di atas atau ragu soal vaksin tetanus, periksa ke puskesmas."),
     "education", "info"),
    ("Saya sedang hamil trimester pertama. Makanan dan aktivitas apa yang harus dihindari?",
     "Wanita 25 tahun, hamil 8 minggu", common_output(
        "Pada trimester pertama, yang terpenting adalah menjaga asupan gizi, menghindari zat berbahaya, dan memeriksakan kehamilan secara teratur.",
        "- Minum asam folat sesuai anjuran dokter/bidan\n- Hindari alkohol, rokok, dan obat tanpa resep dokter\n- Makan makanan bergizi seimbang dan minum air cukup; hindari daging mentah dan susu tidak dipasteurisasi",
        "- Perdarahan dari jalan lahir\n- Mual muntah hebat hingga tidak bisa makan/minum\n- Nyeri perut hebat\n- Demam tinggi",
        "Periksa kehamilan secara teratur di puskesmas atau bidan, dan bawa buku KIA setiap kunjungan."),
     "education", "info"),
    ("Bagaimana cara menurunkan kolesterol secara alami?",
     "Pria 45 tahun, kolesterol total tinggi", common_output(
        "Kolesterol bisa diturunkan dengan perubahan pola makan dan gaya hidup, tapi bila sudah sangat tinggi atau ada faktor risiko lain, obat mungkin tetap diperlukan.",
        "- Kurangi makanan berlemak jenuh (gorengan, jeroan, daging berlemak)\n- Perbanyak serat (sayur, buah, oat) dan ikan\n- Olahraga aerobik 30 menit, 5 kali seminggu, dan berhenti merokok",
        "- Nyeri dada atau sesak saat beraktivitas\n- Kolesterol sangat tinggi walau sudah diet dan olahraga\n- Ada riwayat penyakit jantung keluarga di usia muda",
        "Periksa kolesterol secara berkala dan konsultasikan ke dokter apakah perlu obat tambahan."),
     "education", "info"),
    ("Apa itu asam urat dan makanan apa yang memicunya?",
     "Pria 40 tahun, nyeri sendi jempol kaki", common_output(
        "Asam urat adalah penumpukan kristal asam urat di sendi yang menyebabkan nyeri dan bengkak, sering dipicu makanan tinggi purin dan alkohol.",
        "- Batasi jeroan, daging merah, makanan laut tertentu, dan alkohol (terutama bir)\n- Minum air putih yang banyak\n- Jaga berat badan ideal",
        "- Sendi bengkak, panas, dan sangat nyeri hingga tidak bisa disentuh\n- Demam bersamaan dengan nyeri sendi\n- Benjolan di sekitar sendi (tofi)\n- Nyeri sendi berulang dan makin sering",
        "Periksa ke puskesmas atau dokter untuk tes asam urat dan penanganan yang tepat."),
     "education", "info"),
    ("Bagaimana cara berhenti merokok? Saya sudah mencoba beberapa kali tapi gagal.",
     "Pria 38 tahun, merokok 15 tahun", common_output(
        "Berhenti merokok memang sulit dan sering butuh beberapa kali percobaan — itu normal, bukan kegagalan. Setiap percobaan membuat Anda lebih dekat berhasil.",
        "- Tentukan tanggal berhenti dan beri tahu keluarga untuk dukungan\n- Hindari pemicu (kopi, alkohol, berkumpul dengan perokok) di minggu pertama\n- Ganti kebiasaan merokok dengan aktivitas lain (permen karet, jalan kaki)",
        "- Sesak napas atau nyeri dada\n- Batuk berdarah\n- Gejala putus nikotin yang sangat berat hingga mengganggu",
        "Puskesmas menyediakan konseling berhenti merokok dan, bila perlu, obat bantuan. Jangan ragu meminta bantuan profesional."),
     "education", "info"),
    ("Apa saja tanda-tanda awal diabetes yang perlu diwaspadai?",
     "Dewasa, 35 tahun, keluarga ada riwayat diabetes", common_output(
        "Tanda awal diabetes sering tidak disadari: sering haus, sering buang air kecil, mudah lelah, dan berat badan turun tanpa sebab.",
        "- Periksa gula darah secara berkala, terutama bila ada riwayat keluarga\n- Jaga berat badan dan olahraga teratur\n- Kurangi minuman manis dan makanan tinggi gula",
        "- Sangat haus dengan buang air kecil sangat sering\n- Berat badan turun cepat tanpa sebab\n- Luka sulit sembuh\n- Penglihatan kabur atau kesemutan di tangan/kaki",
        "Bila ada tanda di atas, segera periksa gula darah ke puskesmas atau dokter. Deteksi dini mencegah komplikasi."),
     "education", "info"),
    ("Bagaimana cara menjaga kesehatan mata saat sering bekerja di depan komputer?",
     "Dewasa, 29 tahun, pekerja kantoran", common_output(
        "Kelelahan mata akibat layar bisa dicegah dengan kebiasaan yang benar dan jeda teratur.",
        "- Terapkan aturan 20-20-20: setiap 20 menit, lihat objek jauh selama 20 detik\n- Berkedip lebih sering dan gunakan obat tetes mata pelumas bila mata kering\n- Atur jarak layar sekitar satu lengan dan pastikan pencahayaan cukup",
        "- Penglihatan kabur menetap atau melihat ganda\n- Nyeri mata hebat\n- Mata merah yang tidak hilang\n- Sakit kepala hebat yang berulang",
        "Periksa mata secara berkala, terutama bila sudah memakai kacamata atau keluhan menetap."),
     "education", "info"),
    ("Apa yang harus dilakukan bila anak demam dan kejang?",
     "Ibu dengan anak 3 tahun", common_output(
        "Kejang demam pada anak memang menakutkan, tapi sebagian besar berhenti sendiri dalam beberapa menit. Yang terpenting adalah menjaga anak tetap aman selama kejang.",
        "- Baringkan anak miring agar tidak tersedak\n- Jangan masukkan apa pun ke mulut anak\n- Longgarkan pakaian dan catat durasi kejang",
        "- Kejang lebih dari 5 menit\n- Anak tidak sadar kembali setelah kejang\n- Kejang berulang dalam 24 jam\n- Bibir membiru atau napas tidak normal",
        "Bila muncul tanda di atas, segera ke IGD. Bila ini kejang pertama, periksa ke dokter setelahnya untuk evaluasi."),
     "education", "info"),
    ("Bagaimana cara yang benar memakai inhaler untuk asma?",
     "Dewasa, 26 tahun, baru didiagnosis asma", common_output(
        "Inhaler hanya bekerja bila tekniknya benar. Banyak orang memakai inhaler dengan teknik yang kurang tepat sehingga obat tidak sampai ke paru-paru.",
        "- Kocok inhaler, buang napas perlahan, lalu hisap obat sambil menekan inhaler\n- Tahan napas 10 detik setelah menghirup, lalu buang napas perlahan\n- Berkumur setelah memakai inhaler yang mengandung kortikosteroid",
        "- Sesak tidak membaik setelah inhaler\n- Perlu inhaler lebih sering dari biasanya\n- Tidak bisa bicara kalimat penuh karena sesak\n- Bibir membiru",
        "Minta dokter atau apoteker memeriksa teknik inhaler Anda saat kontrol. Bila sesak memburuk, segera ke IGD."),
     "education", "info"),
    ("Apa saja yang perlu disiapkan sebelum operasi kecil?",
     "Dewasa, 41 tahun, akan operasi hernia", common_output(
        "Persiapan sebelum operasi membantu operasi berjalan lancar dan pemulihan lebih cepat.",
        "- Ikuti instruksi puasa dan obat yang harus dihentikan sebelum operasi\n- Beri tahu dokter semua obat, suplemen, dan alergi Anda\n- Siapkan pendamping dan pakaian yang nyaman",
        "- Demam sebelum hari operasi\n- Luka di area operasi yang terinfeksi\n- Batuk pilek berat menjelang operasi",
        "Ikuti semua instruksi dokter bedah dan anestesi. Bila muncul tanda di atas, segera hubungi rumah sakit."),
     "education", "info"),
    ("Bagaimana cara mencegah demam berdarah di rumah?",
     "Dewasa, 33 tahun, tinggal di daerah endemis DBD", common_output(
        "Demam berdarah dicegah dengan memberantas sarang nyamuk Aedes — nyamuk ini berkembang biak di air bersih yang tergenang.",
        "- Lakukan 3M Plus: Menguras bak mandi, Menutup tempat penampungan air, Mendaur ulang barang bekas\n- Gunakan kelambu dan obat nyamuk\n- Periksa dan bersihkan tempat yang bisa menampung air (pot, talang, ban bekas)",
        "- Demam tinggi mendadak 2-7 hari\n- Nyeri di belakang mata, otot, dan sendi\n- Perdarahan (mimisan, gusi berdarah, bintik merah di kulit)\n- Muntah terus atau nyeri perut hebat",
        "Bila muncul tanda di atas, segera periksa ke puskesmas atau dokter untuk tes darah."),
     "education", "info"),
    ("Apa itu tekanan darah normal dan bagaimana cara mengukurnya di rumah?",
     "Dewasa, 47 tahun", common_output(
        "Tekanan darah normal umumnya di bawah 120/80 mmHg. Hipertensi ditegakkan bila tekanan darah 140/90 mmHg atau lebih pada pengukuran berulang.",
        "- Ukur di pagi hari setelah istirahat 5 menit, duduk dengan punggung bersandar\n- Jangan minum kopi atau merokok 30 menit sebelum mengukur\n- Ukur 2 kali dengan jeda 1-2 menit dan catat hasilnya",
        "- Tekanan darah sangat tinggi disertai sakit kepala hebat atau sesak\n- Hasil pengukuran sangat bervariasi dan membingungkan\n- Tekanan darah tidak terkontrol walau sudah minum obat",
        "Bawa catatan tekanan darah saat kontrol ke dokter. Tensimeter digital di rumah cukup akurat bila digunakan dengan benar."),
     "education", "info"),
    ("Bagaimana cara merawat orang tua yang stroke di rumah?",
     "Dewasa, 45 tahun, ayah baru stroke", common_output(
        "Merawat pasien stroke di rumah membutuhkan kesabaran dan pengetahuan dasar — tujuannya mencegah komplikasi dan membantu pemulihan.",
        "- Bantu latihan gerak sesuai anjuran fisioterapis\n- Jaga kebersihan dan cegah luka tekan dengan mengubah posisi setiap 2 jam\n- Pastikan obat diminum teratur dan kontrol ke dokter sesuai jadwal",
        "- Demam atau sesak napas\n- Luka tekan yang memburuk\n- Pasien sulit menelan atau tersedak saat makan\n- Perubahan kesadaran",
        "Konsultasikan perawatan dengan dokter dan fisioterapis. Perawat homecare bisa membantu bila diperlukan."),
     "education", "info"),
    ("Apa saja makanan yang baik untuk ibu menyusui?",
     "Wanita 27 tahun, menyusui bayi 3 bulan", common_output(
        "Ibu menyusui membutuhkan gizi seimbang dan cairan yang cukup untuk menjaga produksi ASI dan kesehatan ibu.",
        "- Makan makanan bergizi seimbang: protein, sayur, buah, dan karbohidrat kompleks\n- Minum air putih yang banyak (8-10 gelas sehari)\n- Lanjutkan vitamin yang dianjurkan dokter",
        "- ASI sangat berkurang atau bayi tidak naik berat badan\n- Ibu demam atau payudara bengkak dan nyeri\n- Bayi tampak dehidrasi (jarang buang air kecil)",
        "Bila ada masalah menyusui, konsultasikan ke bidan atau konselor laktasi di puskesmas."),
     "education", "info"),
    ("Bagaimana cara mengetahui apakah anak tumbuh kembang dengan normal?",
     "Ibu dengan anak 18 bulan", common_output(
        "Tumbuh kembang anak dipantau melalui berat badan, tinggi badan, dan kemampuan (motorik, bicara, sosial) sesuai usianya, yang tercatat di buku KIA.",
        "- Bawa anak ke posyandu/puskesmas setiap bulan untuk penimbangan dan pemantauan\n- Perhatikan tonggak perkembangan (duduk, merangkak, berjalan, bicara)\n- Beri stimulasi: ajak bicara, bermain, dan membacakan cerita",
        "- Berat badan tidak naik atau turun dari grafik\n- Anak belum bisa berjalan di usia 18 bulan\n- Anak tidak merespons suara atau tidak menunjuk benda\n- Kehilangan kemampuan yang sudah dikuasai",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter anak untuk evaluasi tumbuh kembang."),
     "education", "info"),
    ("Apa itu penyakit jantung koroner dan bagaimana cara mencegahnya?",
     "Pria 50 tahun, ayah meninggal karena serangan jantung", common_output(
        "Penyakit jantung koroner terjadi saat pembuluh darah jantung menyempit akibat penumpukan plak, dan bisa dicegah dengan gaya hidup sehat serta kontrol faktor risiko.",
        "- Berhenti merokok dan hindari asap rokok\n- Olahraga teratur dan jaga berat badan ideal\n- Kontrol tekanan darah, gula darah, dan kolesterol",
        "- Nyeri dada saat beraktivitas\n- Sesak napas yang baru muncul\n- Jantung berdebar tidak teratur\n- Sangat mudah lelah",
        "Bila ada riwayat keluarga penyakit jantung di usia muda, periksa faktor risiko secara berkala ke puskesmas atau dokter."),
     "education", "info"),
    ("Bagaimana cara memakai obat tetes mata yang benar?",
     "Dewasa, 60 tahun, memakai obat tetes mata glaukoma", common_output(
        "Obat tetes mata hanya bekerja bila masuk ke mata dengan benar dan tidak terbuang percuma.",
        "- Cuci tangan, dongakkan kepala, tarik kelopak bawah, dan teteskan satu tetes\n- Tutup mata perlahan dan tekan sudut mata dalam selama 1 menit\n- Jangan menyentuhkan ujung botol ke mata",
        "- Mata sangat merah, nyeri, atau penglihatan kabur\n- Keluar cairan dari mata\n- Obat tetes tidak membantu dan tekanan mata tetap tinggi",
        "Bila memakai lebih dari satu jenis obat tetes, beri jeda 5 menit antar obat. Periksa tekanan mata secara berkala."),
     "education", "info"),
    ("Apa yang harus dilakukan bila lupa minum obat darah tinggi?",
     "Wanita 55 tahun, hipertensi", common_output(
        "Lupa minum obat darah tinggi sesekali adalah hal yang umum, dan penanganannya tergantung seberapa dekat dengan jadwal berikutnya.",
        "- Minum segera saat ingat, kecuali sudah dekat dengan jadwal dosis berikutnya — dalam hal itu lewati dosis yang terlupa\n- Jangan minum dosis ganda untuk mengganti yang terlupa\n- Catat kejadian lupa minum obat untuk dilaporkan saat kontrol",
        "- Tekanan darah sangat tinggi disertai gejala\n- Sering lupa minum obat hingga tekanan darah tidak terkontrol",
        "Bila sering lupa, gunakan alarm atau kotak obat mingguan. Konsultasikan ke dokter bila tekanan darah sulit terkontrol."),
     "education", "info"),
    ("Bagaimana cara mencegah osteoporosis di usia lanjut?",
     "Wanita 58 tahun, menopause", common_output(
        "Osteoporosis (tulang keropos) bisa dicegah dan diperlambat dengan asupan kalsium dan vitamin D yang cukup, olahraga, dan menghindari faktor risiko.",
        "- Konsumsi makanan kaya kalsium (susu, ikan teri, sayuran hijau) dan vitamin D\n- Olahraga beban dan jalan kaki secara teratur\n- Hindari merokok dan alkohol berlebihan",
        "- Nyeri punggung hebat mendadak\n- Tinggi badan berkurang jelas\n- Patah tulang akibat jatuh ringan",
        "Periksa kepadatan tulang bila ada faktor risiko, dan konsultasikan ke dokter apakah perlu suplemen atau obat."),
     "education", "info"),
    ("Apa saja gejala awal kanker yang perlu diwaspadai?",
     "Dewasa, 44 tahun, khawatir karena keluarga ada riwayat kanker", common_output(
        "Gejala awal kanker sering tidak spesifik, tapi ada beberapa tanda yang perlu diwaspadai dan diperiksa bila menetap.",
        "- Benjolan yang tidak hilang atau makin besar\n- Penurunan berat badan tanpa sebab\n- Batuk atau suara serak yang tidak sembuh\n- Perubahan pada tahi lalat atau luka yang tidak sembuh\n- Perdarahan yang tidak biasa",
        "- Benjolan yang tumbuh cepat\n- Perdarahan hebat\n- Nyeri hebat yang tidak membaik",
        "Bila ada tanda yang menetap lebih dari 2-3 minggu, periksa ke puskesmas atau dokter. Deteksi dini sangat meningkatkan peluang sembuh."),
     "education", "info"),
    ("Bagaimana cara menjaga kesehatan ginjal?",
     "Dewasa, 40 tahun, ada riwayat penyakit ginjal keluarga", common_output(
        "Kesehatan ginjal dijaga dengan mengontrol tekanan darah dan gula darah, minum air cukup, dan menghindari obat yang merusak ginjal.",
        "- Minum air putih cukup (sesuai kebutuhan, tidak berlebihan)\n- Kurangi garam dan hindari obat pereda nyeri berlebihan tanpa resep\n- Kontrol tekanan darah dan gula darah secara berkala",
        "- Urine berbusa berlebihan atau berdarah\n- Bengkak pada kaki atau wajah\n- Sangat lelah atau mual terus-menerus\n- Buang air kecil sangat sedikit atau sangat sering",
        "Bila ada tanda di atas atau riwayat keluarga penyakit ginjal, periksa fungsi ginjal secara berkala ke puskesmas atau dokter."),
     "education", "info"),
    ("Apa itu anemia dan bagaimana cara mengatasinya?",
     "Wanita 22 tahun, sering pusing dan lemas", common_output(
        "Anemia adalah kondisi kekurangan sel darah merah atau hemoglobin, yang menyebabkan tubuh kekurangan oksigen — gejalanya lemas, pusing, dan mudah capek.",
        "- Makan makanan kaya zat besi (daging merah, hati, bayam) bersama vitamin C (jeruk, tomat)\n- Hindari minum teh/kopi bersamaan dengan makan karena menghambat penyerapan zat besi\n- Minum suplemen zat besi hanya bila diresepkan dokter",
        "- Sesak napas atau nyeri dada\n- Jantung berdebar terus-menerus\n- Sangat pucat atau bibir/kuku pucat\n- Pingsan",
        "Periksa ke puskesmas atau dokter untuk tes darah. Bila anemia terkonfirmasi, dokter akan mencari penyebab dan pengobatannya."),
     "education", "info"),
    ("Bagaimana cara yang benar membersihkan luka bakar ringan di rumah?",
     "Dewasa, 31 tahun, terkena minyak panas", common_output(
        "Luka bakar ringan bisa dirawat di rumah bila luasnya kecil dan tidak dalam, dengan pendinginan yang benar sebagai langkah pertama.",
        "- Alirkan air dingin (bukan es) pada luka selama 10-20 menit segera setelah terbakar\n- Tutup luka dengan perban steril yang longgar\n- Jangan mengoleskan pasta gigi, mentega, atau kecap pada luka bakar",
        "- Luka bakar luas atau dalam\n- Luka bakar di wajah, tangan, atau area sensitif\n- Kulit tampak putih/pucat dan tidak terasa nyeri (bisa luka bakar dalam)\n- Tanda infeksi (kemerahan menyebar, bernanah, demam)",
        "Bila muncul tanda di atas, segera ke puskesmas atau IGD."),
     "education", "info"),
    ("Apa saja yang perlu diperhatikan saat puasa bagi penderita diabetes?",
     "Pria 55 tahun, diabetes, akan berpuasa Ramadan", common_output(
        "Penderita diabetes yang ingin berpuasa perlu berkonsultasi dengan dokter terlebih dahulu, karena puasa mengubah pola makan dan obat — dan bisa berisiko bila tidak disiapkan.",
        "- Periksa gula darah lebih sering saat berpuasa\n- Sahur dengan makanan berserat dan protein, hindari makanan manis berlebihan\n- Tetap minum air cukup saat berbuka dan sahur",
        "- Gula darah sangat rendah (berkeringat dingin, gemetar, bingung)\n- Gula darah sangat tinggi disertai mual atau napas berbau buah\n- Dehidrasi berat",
        "Bila gula darah sangat rendah, segera berbuka — keselamatan lebih utama. Konsultasikan penyesuaian obat dengan dokter sebelum Ramadan."),
     "education", "info"),
    ("Bagaimana cara mencegah penularan TBC di rumah?",
     "Dewasa, 37 tahun, anggota keluarga didiagnosis TBC", common_output(
        "TBC menular lewat udara saat penderita batuk, tapi penularan bisa dicegah dengan pengobatan yang tuntas dan ventilasi yang baik.",
        "- Pastikan penderita minum obat TBC sampai tuntas (6 bulan) tanpa putus\n- Buka jendela dan jaga sirkulasi udara di rumah\n- Penderita memakai masker saat batuk, dan anggota keluarga yang bergejala segera periksa",
        "- Batuk lebih dari 2 minggu\n- Demam dan keringat malam\n- Berat badan turun tanpa sebab\n- Batuk berdarah",
        "Seluruh anggota keluarga yang kontak erat sebaiknya diperiksa ke puskesmas. TBC bisa disembuhkan bila obat diminum tuntas."),
     "education", "info"),
    ("Apa itu GERD dan bagaimana cara mengatasinya?",
     "Dewasa, 36 tahun, sering dada terasa panas setelah makan", common_output(
        "GERD adalah naiknya asam lambung ke kerongkongan yang menyebabkan dada terasa panas (heartburn), dan umumnya bisa dikontrol dengan perubahan pola makan dan gaya hidup.",
        "- Makan dalam porsi kecil tapi sering, hindari makan larut malam\n- Hindari pemicu: makanan pedas, asam, berlemak, kopi, dan cokelat\n- Tidur dengan kepala lebih tinggi dan jangan langsung berbaring setelah makan",
        "- Nyeri dada yang tidak hilang atau menjalar ke lengan\n- Sulit menelan atau nyeri saat menelan\n- Muntah darah atau buang air besar hitam\n- Berat badan turun tanpa sebab",
        "Bila muncul tanda di atas atau tidak membaik, periksa ke puskesmas atau dokter. Nyeri dada harus dipastikan bukan dari jantung."),
     "education", "info"),
    ("Bagaimana cara merawat bayi yang baru lahir di minggu pertama?",
     "Ibu baru melahirkan, bayi 5 hari", common_output(
        "Minggu pertama bayi baru lahir adalah masa penyesuaian — yang terpenting adalah menyusui yang cukup, menjaga kebersihan tali pusat, dan memantau tanda bahaya.",
        "- Susui bayi 8-12 kali sehari, jangan tunggu bayi menangis keras\n- Jaga tali pusat tetap kering dan bersih; jangan diberi apa pun\n- Ganti popok secara rutin dan perhatikan buang air kecil/besar bayi",
        "- Bayi tidak mau menyusu atau sangat lemas\n- Demam atau tubuh terasa dingin\n- Kulit dan mata sangat kuning\n- Napas cepat atau sesak\n- Tali pusat bernanah atau berbau",
        "Bila muncul tanda di atas, segera ke puskesmas atau dokter. Kunjungan neonatal pertama sebaiknya dilakukan dalam minggu pertama."),
     "education", "info"),
    ("Apa saja vitamin yang penting untuk anak dan apakah perlu suplemen?",
     "Ibu dengan anak 4 tahun", common_output(
        "Anak yang makan bergizi seimbang umumnya tidak membutuhkan suplemen vitamin tambahan. Vitamin terbaik berasal dari makanan sehari-hari.",
        "- Beri makanan bervariasi: sayur, buah, protein, dan karbohidrat\n- Pastikan anak mendapat vitamin D dari sinar matahari pagi secukupnya\n- Jangan memberi suplemen dosis tinggi tanpa arahan dokter",
        "- Anak sangat pilih-pilih makanan hingga berat badan tidak naik\n- Sering sakit atau luka sulit sembuh\n- Tulang tampak bengkok atau gigi bermasalah",
        "Bila ada kekhawatiran gizi, periksa ke puskesmas atau dokter anak. Suplemen hanya diperlukan bila ada kekurangan yang terkonfirmasi."),
     "education", "info"),
    ("Bagaimana cara mengatasi sembelit pada anak?",
     "Ibu dengan anak 5 tahun, susah buang air besar", common_output(
        "Sembelit pada anak umumnya disebabkan kurang serat, kurang minum, atau menahan buang air besar — dan sering membaik dengan perubahan pola makan dan kebiasaan.",
        "- Perbanyak serat (buah, sayur, roti gandum) dan minum air cukup\n- Biasakan anak buang air besar di jam yang sama setiap hari, jangan terburu-buru\n- Dorong anak aktif bergerak dan jangan menahan buang air besar",
        "- Darah pada tinja\n- Perut kembung keras dan nyeri hebat\n- Muntah atau tidak mau makan\n- Sembelit lebih dari 2 minggu tanpa perbaikan",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter anak. Jangan memberi obat pencahar tanpa arahan medis."),
     "education", "info"),
    ("Apa itu kolesterol baik dan jahat, dan berapa kadar normalnya?",
     "Dewasa, 43 tahun", common_output(
        "Kolesterol terdiri dari LDL ('jahat') yang menumpuk di pembuluh darah dan HDL ('baik') yang membantu membersihkannya. Kadar normal LDL umumnya di bawah 100 mg/dL, dan HDL di atas 40 mg/dL untuk pria dan 50 mg/dL untuk wanita.",
        "- Kurangi lemak jenuh dan lemak trans\n- Olahraga teratur meningkatkan HDL\n- Berhenti merokok dan jaga berat badan ideal",
        "- Nyeri dada atau sesak saat beraktivitas\n- Kolesterol LDL sangat tinggi walau sudah diet\n- Ada riwayat penyakit jantung keluarga di usia muda",
        "Periksa profil lipid secara berkala dan konsultasikan hasilnya ke dokter."),
     "education", "info"),
    ("Bagaimana cara menjaga kesehatan mental di tengah tekanan pekerjaan?",
     "Dewasa, 34 tahun, stres kerja", common_output(
        "Kesehatan mental sama pentingnya dengan kesehatan fisik, dan stres kerja yang tidak dikelola bisa berdampak pada tubuh dan kehidupan sehari-hari.",
        "- Tetapkan batas kerja yang jelas dan luangkan waktu untuk istirahat\n- Olahraga teratur dan tidur cukup\n- Bicara dengan orang yang dipercaya tentang tekanan yang dirasakan",
        "- Pikiran untuk menyakiti diri sendiri\n- Tidak bisa tidur atau bekerja selama berminggu-minggu\n- Menarik diri dari keluarga dan teman\n- Menggunakan alkohol atau obat untuk mengatasi stres",
        "Bila muncul tanda di atas atau stres sangat mengganggu, periksa ke puskesmas atau dokter. Konseling profesional sangat membantu dan bukan tanda kelemahan."),
     "education", "info"),
]

# ---------------------------------------------------------------------------
# REFERRAL — health system navigation (train)
# ---------------------------------------------------------------------------
REFERRAL = [
    ("Saya tidak punya BPJS dan sakit gigi sudah 3 hari. Ke mana saya harus berobat dan berapa biayanya?",
     "Dewasa, tidak punya BPJS", common_output(
        "Untuk sakit gigi tanpa BPJS, Anda bisa berobat ke puskesmas (biaya terjangkau) atau klinik gigi swasta. Puskesmas melayani pasien umum dengan tarif yang ditetapkan pemerintah daerah.",
        "- Bawa KTP saat berobat ke puskesmas\n- Tanyakan tarif di loket sebelum pemeriksaan\n- Bila ingin BPJS, daftar di kantor BPJS Kesehatan atau lewat aplikasi Mobile JKN",
        "- Nyeri gigi hebat yang tidak membaik\n- Gusi bengkak besar disertai demam\n- Sulit membuka mulut atau menelan",
        "Sakit gigi sebaiknya tidak ditunda — infeksi gigi bisa menyebar. Puskesmas adalah pilihan pertama yang paling terjangkau."),
     "referral", "info"),
    ("Kapan saya harus ke puskesmas dan kapan harus langsung ke IGD rumah sakit?",
     "Dewasa, bingung memilih fasilitas kesehatan", common_output(
        "Puskesmas untuk keluhan ringan-sedang dan kontrol rutin; IGD untuk kondisi gawat darurat yang mengancam nyawa atau fungsi tubuh.",
        "Ke puskesmas bila:\n- Demam, batuk, pilek, diare ringan\n- Kontrol penyakit kronis (hipertensi, diabetes)\n- Imunisasi dan pemeriksaan kehamilan\n\nKe IGD bila:\n- Nyeri dada, sesak berat, atau stroke\n- Perdarahan hebat atau cedera serius\n- Penurunan kesadaran atau kejang\n- Keracunan atau luka bakar luas",
        "- Ragu apakah kondisi termasuk gawat darurat — bila ragu, lebih baik ke IGD\n- Gejala memburuk dengan cepat",
        "Bila menggunakan BPJS, puskesmas adalah fasilitas kesehatan tingkat pertama (FKTP) Anda. IGD bisa langsung dikunjungi tanpa rujukan bila gawat darurat."),
     "referral", "info"),
    ("Saya peserta BPJS dan dirujuk ke rumah sakit. Apa yang harus saya bawa?",
     "Dewasa, peserta BPJS, dapat rujukan", common_output(
        "Untuk berobat dengan rujukan BPJS ke rumah sakit, siapkan dokumen agar tidak bolak-balik.",
        "- Kartu BPJS/KIS dan KTP\n- Surat rujukan dari puskesmas/FKTP (asli)\n- Hasil pemeriksaan atau resep obat sebelumnya bila ada\n- Buku KIA bila pasien ibu hamil/anak",
        "- Surat rujukan sudah kedaluwarsa (biasanya berlaku 3 bulan)\n- Rujukan ke poli yang tidak sesuai dengan keluhan",
        "Datang sesuai jadwal poli tujuan. Bila rujukan habis masa berlakunya, minta rujukan baru di FKTP Anda."),
     "referral", "info"),
    ("Anak saya demam 39 derajat dan sudah 2 hari. Apakah perlu ke dokter atau cukup dirawat di rumah?",
     "Anak 6 tahun, demam 2 hari", common_output(
        "Demam 39 derajat selama 2 hari pada anak perlu dinilai — bila anak masih aktif dan mau minum, perawatan di rumah bisa dilanjutkan dengan pemantauan, tapi bila ada tanda bahaya, segera periksa.",
        "- Beri obat penurun panas sesuai dosis anak (tanyakan ke apoteker bila ragu)\n- Kompres hangat dan beri minum yang banyak\n- Pantau suhu secara berkala",
        "- Anak lemas, tidak mau minum, atau tidak buang air kecil\n- Sesak napas atau kejang\n- Demam lebih dari 3 hari\n- Muncul ruam atau muntah terus",
        "Bila ragu, periksa ke puskesmas — lebih baik periksa dan ternyata tidak apa-apa daripada terlambat."),
     "referral", "info"),
    ("Saya ingin periksa kesehatan lengkap (medical check-up). Di mana dan apa saja yang diperiksa?",
     "Dewasa, 40 tahun, ingin MCU", common_output(
        "Medical check-up (MCU) bisa dilakukan di puskesmas, klinik, atau rumah sakit. Paketnya bervariasi dari dasar hingga lengkap.",
        "- MCU dasar: tekanan darah, gula darah, kolesterol, urine, dan rontgen dada\n- Bawa KTP dan puasa 8-12 jam bila ada tes darah\n- Tanyakan paket dan biaya di fasilitas yang dituju",
        "- Hasil menunjukkan kelainan yang butuh tindak lanjut segera\n- Nyeri dada atau sesak saat MCU",
        "Untuk skrining rutin, MCU setahun sekali cukup bagi kebanyakan orang dewasa. Bila ada faktor risiko, dokter akan menyarankan pemeriksaan lebih sering."),
     "referral", "info"),
    ("Saya hamil dan belum pernah periksa kehamilan. Ke mana saya harus pergi dan apa yang dibawa?",
     "Wanita 24 tahun, hamil 3 bulan, belum periksa", common_output(
        "Pemeriksaan kehamilan pertama sebaiknya dilakukan sedini mungkin di puskesmas atau bidan, dan gratis bagi peserta BPJS.",
        "- Bawa KTP dan kartu BPJS bila ada\n- Anda akan mendapat buku KIA untuk mencatat seluruh pemeriksaan kehamilan\n- Jadwal minimal: 1 kali trimester 1, 1 kali trimester 2, 2 kali trimester 3",
        "- Perdarahan dari jalan lahir\n- Mual muntah hebat hingga tidak bisa makan/minum\n- Nyeri perut hebat\n- Demam tinggi",
        "Segera periksa kehamilan di puskesmas terdekat. Pemeriksaan dini penting untuk mendeteksi risiko dan merencanakan persalinan."),
     "referral", "info"),
    ("Bagaimana cara mendapatkan obat gratis di puskesmas?",
     "Dewasa, peserta BPJS", common_output(
        "Peserta BPJS mendapatkan obat gratis di puskesmas sesuai resep dokter dan formularium (daftar obat) yang berlaku.",
        "- Berobat di FKTP tempat Anda terdaftar\n- Obat diberikan sesuai resep dokter setelah pemeriksaan\n- Bila obat tidak tersedia, tanyakan ke apotek puskesmas atau minta pengganti yang setara",
        "- Obat yang diresepkan tidak tersedia dan tidak ada pengganti\n- Diminta membayar obat yang seharusnya ditanggung BPJS",
        "Bila ada masalah, tanyakan ke petugas puskesmas atau hubungi care center BPJS 165."),
     "referral", "info"),
    ("Saya ingin donor darah. Apa syaratnya dan di mana?",
     "Dewasa, 28 tahun, sehat", common_output(
        "Donor darah bisa dilakukan di Unit Donor Darah PMI atau mobil unit donor darah. Satu kantong darah Anda bisa menyelamatkan hingga 3 nyawa.",
        "- Syarat umum: usia 17-60 tahun, berat badan minimal 45 kg, sehat, dan tidak sedang minum obat tertentu\n- Bawa KTP dan pastikan tidur cukup serta makan sebelum donor\n- Setelah donor, istirahat dan minum yang banyak",
        "- Demam atau sedang sakit\n- Baru saja menjalani operasi atau tato\n- Tekanan darah atau hemoglobin tidak memenuhi syarat",
        "Petugas akan memeriksa kesehatan Anda sebelum donor. Bila tidak memenuhi syarat, Anda akan diberi tahu alasannya."),
     "referral", "info"),
    ("Kakek saya butuh kursi roda dan perawatan di rumah. Apakah ada bantuan dari pemerintah?",
     "Dewasa, kakek 78 tahun, sulit berjalan", common_output(
        "Pemerintah menyediakan beberapa bantuan untuk lansia dan penyandang disabilitas, termasuk melalui puskesmas dan dinas sosial.",
        "- Tanyakan ke puskesmas tentang program homecare atau kunjungan rumah\n- Hubungi dinas sosial setempat untuk bantuan alat bantu (kursi roda, tongkat)\n- Peserta BPJS bisa mendapat rujukan fisioterapi",
        "- Luka tekan yang memburuk\n- Pasien sulit makan/minum atau tersedak\n- Demam atau sesak napas",
        "Bila kakek sulit dibawa ke fasilitas kesehatan, tanyakan layanan kunjungan rumah di puskesmas terdekat."),
     "referral", "info"),
    ("Saya mengalami kecelakaan kerja. Apakah biaya berobat ditanggung BPJS Ketenagakerjaan?",
     "Dewasa, kecelakaan kerja", common_output(
        "Kecelakaan kerja ditanggung oleh BPJS Ketenagakerjaan (Jaminan Kecelakaan Kerja/JKK) bila Anda terdaftar sebagai peserta.",
        "- Laporkan kecelakaan ke atasan/HRD dan minta surat keterangan kecelakaan kerja\n- Berobat ke fasilitas kesehatan yang bekerja sama atau IGD terdekat\n- Simpan semua bukti dan kuitansi pengobatan",
        "- Cedera berat atau perdarahan hebat\n- Penurunan kesadaran",
        "Segera berobat dulu — urusan administrasi bisa menyusul. Bila perusahaan tidak mendaftarkan Anda, laporkan ke Disnaker setempat."),
     "referral", "info"),
    ("Di mana saya bisa mendapatkan layanan kesehatan jiwa yang terjangkau?",
     "Dewasa, merasa cemas dan sedih berkepanjangan", common_output(
        "Layanan kesehatan jiwa tersedia di puskesmas (konseling dasar), RSUD (poli jiwa), dan beberapa layanan daring. Peserta BPJS bisa dirujuk ke poli jiwa.",
        "- Datang ke puskesmas dan ceritakan keluhan Anda — dokter akan menilai dan merujuk bila perlu\n- Beberapa RSUD memiliki poli jiwa dengan tarif BPJS\n- Layanan konseling daring juga tersedia, tapi pastikan dari penyedia yang kredibel",
        "- Pikiran untuk menyakiti diri sendiri — segera hubungi 119 atau ke IGD\n- Tidak bisa berfungsi sehari-hari selama berminggu-minggu",
        "Mencari bantuan untuk kesehatan jiwa bukan tanda kelemahan. Puskesmas adalah langkah pertama yang baik."),
     "referral", "info"),
    ("Saya ingin berhenti minum obat karena merasa sudah sembuh. Apakah boleh?",
     "Dewasa, minum obat hipertensi 3 bulan", common_output(
        "Merasa sembuh bukan berarti penyakit sudah hilang — terutama untuk penyakit kronis seperti hipertensi dan diabetes, obat bekerja menjaga kondisi tetap stabil.",
        "- Jangan menghentikan obat kronis tanpa konsultasi dokter\n- Bila ada efek samping, ceritakan ke dokter agar obat bisa disesuaikan\n- Bawa catatan tekanan darah/gula darah saat kontrol",
        "- Gejala kambuh setelah berhenti obat\n- Tekanan darah atau gula darah melonjak",
        "Dokter yang menentukan apakah obat bisa dikurangi atau dihentikan, berdasarkan hasil pemeriksaan — bukan berdasarkan perasaan semata."),
     "referral", "info"),
    ("Bagaimana cara daftar BPJS Kesehatan untuk keluarga saya?",
     "Dewasa, belum punya BPJS", common_output(
        "Pendaftaran BPJS Kesehatan bisa dilakukan di kantor BPJS, lewat aplikasi Mobile JKN, atau lewat website resmi.",
        "- Siapkan KTP dan Kartu Keluarga\n- Pilih kelas iuran (1, 2, atau 3) sesuai kemampuan\n- Bayar iuran pertama; kartu aktif 14 hari setelah pendaftaran (kecuali kondisi tertentu)",
        "- Butuh berobat darurat sebelum kartu aktif — IGD tetap melayani, urus administrasi setelahnya",
        "Bila tidak mampu membayar iuran, tanyakan ke dinas sosial tentang PBI (Penerima Bantuan Iuran) yang iurannya dibayar pemerintah."),
     "referral", "info"),
    ("Anak saya perlu operasi amandel. Apakah ditanggung BPJS dan bagaimana prosedurnya?",
     "Ibu dengan anak 8 tahun, disarankan operasi amandel", common_output(
        "Operasi amandel (tonsilektomi) ditanggung BPJS bila ada indikasi medis dan mengikuti prosedur rujukan berjenjang.",
        "- Periksa ke FKTP (puskesmas) dan minta rujukan ke dokter THT bila diperlukan\n- Dokter THT akan menilai apakah operasi memang diperlukan\n- Ikuti jadwal operasi dan instruksi persiapan dari rumah sakit",
        "- Demam atau infeksi aktif menjelang operasi\n- Perdarahan setelah operasi",
        "Operasi amandel hanya dilakukan bila ada indikasi jelas (misalnya infeksi berulang atau sumbatan napas saat tidur)."),
     "referral", "info"),
    ("Saya tinggal di desa jauh dari puskesmas. Apakah ada layanan kesehatan yang datang ke desa?",
     "Dewasa, tinggal di desa terpencil", common_output(
        "Puskesmas memiliki program kunjungan ke desa melalui posyandu, puskesmas keliling, dan kunjungan rumah untuk kasus tertentu.",
        "- Tanyakan jadwal posyandu dan puskesmas keliling di desa Anda\n- Kader kesehatan desa bisa membantu menghubungkan dengan puskesmas\n- Untuk ibu hamil dan balita, posyandu adalah titik layanan terdekat",
        "- Kondisi gawat darurat — segera cari transportasi ke fasilitas terdekat\n- Ibu hamil dengan tanda bahaya",
        "Bila akses sangat sulit, hubungi kader kesehatan atau perangkat desa untuk bantuan transportasi rujukan."),
     "referral", "info"),
    ("Bagaimana cara mendapatkan surat rujukan untuk berobat ke rumah sakit besar?",
     "Dewasa, peserta BPJS", common_output(
        "Rujukan BPJS mengikuti sistem berjenjang: dari FKTP (puskesmas/klinik) ke RS tipe D/C, lalu ke RS tipe B/A bila diperlukan.",
        "- Periksa dulu ke FKTP tempat Anda terdaftar\n- Dokter FKTP akan membuat surat rujukan bila kondisi membutuhkan penanganan lanjutan\n- Surat rujukan berlaku 3 bulan dan untuk satu kali kunjungan pertama",
        "- Kondisi gawat darurat — langsung ke IGD tanpa rujukan\n- Rujukan ditolak tanpa alasan jelas — tanyakan ke petugas BPJS",
        "Bila RS tujuan tidak bisa menangani, RS akan merujuk Anda ke RS yang lebih tinggi."),
     "referral", "info"),
    ("Saya ingin vaksin flu dan vaksin COVID. Di mana bisa mendapatkannya?",
     "Dewasa, 35 tahun", common_output(
        "Vaksin flu tersedia di puskesmas, klinik, dan rumah sakit. Vaksin COVID tersedia melalui program pemerintah di puskesmas dan sentra vaksinasi.",
        "- Tanyakan ketersediaan vaksin di puskesmas terdekat\n- Bawa KTP dan kartu BPJS bila ada\n- Vaksin flu dianjurkan setahun sekali, terutama bagi lansia, ibu hamil, dan penderita penyakit kronis",
        "- Reaksi alergi berat setelah vaksin (segera ke IGD)\n- Demam tinggi lebih dari 2 hari setelah vaksin",
        "Tanyakan ke puskesmas tentang jadwal dan jenis vaksin yang tersedia."),
     "referral", "info"),
    ("Apa yang harus saya lakukan bila obat yang diresepkan habis sebelum jadwal kontrol?",
     "Dewasa, obat hipertensi habis", common_output(
        "Obat kronis yang habis sebelum jadwal kontrol sebaiknya segera diurus agar tidak terputus.",
        "- Datang lebih awal ke puskesmas untuk kontrol dan perpanjangan resep\n- Bawa resep atau kemasan obat sebelumnya\n- Jangan membeli obat keras tanpa resep di warung",
        "- Tekanan darah atau gula darah melonjak karena obat terputus\n- Gejala penyakit kambuh",
        "Bila kontrol masih jauh, puskesmas biasanya bisa memberikan resep ulang setelah pemeriksaan singkat."),
     "referral", "info"),
    ("Saya menemukan kucing liar yang sakit di depan rumah. Apakah bisa menularkan penyakit ke keluarga?",
     "Dewasa, ada kucing liar sakit", common_output(
        "Hewan liar yang sakit bisa membawa penyakit (misalnya rabies, toksoplasmosis, atau jamur kulit), tapi risiko bisa dikurangi dengan tidak menyentuh langsung dan menjaga kebersihan.",
        "- Jangan menyentuh hewan liar yang sakit dengan tangan kosong\n- Hubungi dinas peternakan atau puskesmas hewan setempat\n- Cuci tangan setelah berada di area tempat hewan tersebut",
        "- Tergigit atau tercakar hewan liar — segera cuci luka dan periksa ke puskesmas untuk vaksin rabies\n- Demam atau ruam setelah kontak dengan hewan sakit",
        "Bila tergigit hewan liar, jangan menunda — vaksin rabies harus diberikan sesegera mungkin."),
     "referral", "info"),
    ("Bagaimana cara melaporkan makanan yang diduga menyebabkan keracunan massal?",
     "Dewasa, banyak tetangga keracunan setelah hajatan", common_output(
        "Keracunan massal harus segera dilaporkan agar sumbernya bisa ditelusuri dan korban lain bisa ditangani.",
        "- Laporkan ke puskesmas terdekat atau dinas kesehatan setempat\n- Simpan contoh makanan yang dicurigai bila masih ada\n- Catat siapa saja yang makan dan gejalanya",
        "- Korban muntah terus atau tidak sadar\n- Banyak korban dalam waktu singkat\n- Ada korban anak-anak atau lansia",
        "Segera bawa korban yang bergejala berat ke puskesmas atau IGD. Laporan cepat membantu mencegah korban bertambah."),
     "referral", "info"),
]

# ---------------------------------------------------------------------------
# WELLNESS — general wellness & mental health (train)
# ---------------------------------------------------------------------------
WELLNESS = [
    ("Saya merasa stres terus karena pekerjaan dan sulit tidur. Apa yang bisa saya lakukan tanpa obat?",
     "Dewasa, 34 tahun, stres kerja", common_output(
        "Stres kerja yang tidak dikelola bisa memengaruhi tidur dan kesehatan. Ada beberapa cara mandiri yang terbukti membantu sebelum mempertimbangkan obat.",
        "- Tetapkan batas kerja yang jelas dan luangkan waktu untuk istirahat\n- Olahraga teratur, bahkan jalan kaki 30 menit sehari membantu\n- Latihan napas dalam dan relaksasi otot sebelum tidur",
        "- Pikiran untuk menyakiti diri sendiri\n- Tidak bisa tidur atau bekerja selama berminggu-minggu\n- Menarik diri dari keluarga dan teman",
        "Bila stres sangat mengganggu kehidupan sehari-hari, periksa ke puskesmas atau dokter. Konseling profesional sangat membantu."),
     "wellness", "info"),
    ("Berapa lama waktu tidur yang ideal untuk orang dewasa?",
     "Dewasa, 28 tahun", common_output(
        "Orang dewasa umumnya membutuhkan 7-9 jam tidur per malam. Kualitas tidur sama pentingnya dengan durasinya.",
        "- Tidur dan bangun di jam yang sama setiap hari\n- Hindari layar dan kafein 2-3 jam sebelum tidur\n- Buat kamar gelap, sejuk, dan tenang",
        "- Mendengkur keras dengan henti napas saat tidur\n- Mengantuk berat di siang hari hingga mengganggu kerja\n- Sulit tidur lebih dari 3 minggu",
        "Bila gangguan tidur menetap, periksa ke puskesmas atau dokter."),
     "wellness", "info"),
    ("Olahraga apa yang aman untuk lansia dengan lutut yang sering nyeri?",
     "Wanita 65 tahun, nyeri lutut", common_output(
        "Lansia dengan nyeri lutut tetap bisa berolahraga — pilih olahraga yang tidak membebani sendi.",
        "- Jalan kaki di permukaan datar, berenang, atau senam lansia\n- Latihan penguat otot paha dengan beban ringan\n- Hindari lari dan lompat yang membebani lutut",
        "- Nyeri lutut hebat atau bengkak setelah olahraga\n- Lutut terkunci atau tidak bisa diluruskan\n- Sesak napas atau nyeri dada saat olahraga",
        "Konsultasikan program olahraga dengan dokter atau fisioterapis, terutama bila ada penyakit jantung atau sendi yang berat."),
     "wellness", "info"),
    ("Apakah aman berolahraga saat sedang flu ringan?",
     "Dewasa, 30 tahun, flu ringan", common_output(
        "Olahraga ringan saat flu ringan umumnya aman, tapi olahraga berat sebaiknya ditunda sampai sembuh.",
        "- Bila gejala hanya di atas leher (pilek, hidung tersumbat), olahraga ringan boleh dilakukan\n- Kurangi intensitas dan durasi\n- Minum air yang banyak",
        "- Demam, nyeri otot berat, atau sesak\n- Gejala di bawah leher (batuk berat, nyeri dada)\n- Sangat lelah atau pusing",
        "Bila gejala di bawah leher atau demam, istirahat total sampai sembuh."),
     "wellness", "info"),
    ("Bagaimana cara menjaga berat badan ideal tanpa diet ketat?",
     "Dewasa, 36 tahun, berat badan naik", common_output(
        "Berat badan ideal dijaga dengan perubahan kebiasaan yang berkelanjutan, bukan diet ketat yang sulit dipertahankan.",
        "- Makan dengan piring kecil dan kunyah perlahan\n- Perbanyak sayur dan kurangi minuman manis\n- Bergerak aktif setiap hari (jalan kaki, naik tangga)",
        "- Berat badan naik atau turun drastis tanpa sebab\n- Gangguan makan (muntah setelah makan, takut makan)\n- Sesak atau nyeri dada saat aktivitas",
        "Bila berat badan sulit dikontrol, konsultasikan ke puskesmas atau ahli gizi."),
     "wellness", "info"),
    ("Saya sering merasa kesepian setelah pensiun. Apa yang bisa saya lakukan?",
     "Pria 62 tahun, baru pensiun", common_output(
        "Kesepian setelah pensiun adalah hal yang umum dan bisa memengaruhi kesehatan. Tetap terhubung dengan orang lain sangat penting.",
        "- Ikuti kegiatan komunitas (posyandu lansia, pengajian, senam)\n- Jaga rutinitas harian dan tetap aktif\n- Hubungi keluarga dan teman secara teratur",
        "- Merasa sedih atau putus asa yang menetap\n- Menarik diri sepenuhnya dari orang lain\n- Pikiran untuk menyakiti diri sendiri",
        "Bila perasaan sedih menetap lebih dari 2 minggu, periksa ke puskesmas atau dokter. Dukungan sosial dan konseling sangat membantu."),
     "wellness", "info"),
    ("Apakah kopi baik atau buruk untuk kesehatan?",
     "Dewasa, 40 tahun, minum kopi 2 gelas sehari", common_output(
        "Kopi dalam jumlah sedang (2-3 gelas sehari) umumnya aman bagi kebanyakan orang dewasa sehat, dan bahkan dikaitkan dengan beberapa manfaat — tapi berlebihan bisa menimbulkan masalah.",
        "- Batasi 2-3 gelas sehari dan hindari kopi di sore/malam hari bila mengganggu tidur\n- Kurangi gula dan krimer berlebihan\n- Perhatikan reaksi tubuh Anda terhadap kafein",
        "- Jantung berdebar atau nyeri dada setelah minum kopi\n- Sulit tidur berkepanjangan\n- Maag kambuh setelah minum kopi",
        "Bila ada hipertensi, gangguan irama jantung, atau maag, konsultasikan batas kopi yang aman dengan dokter."),
     "wellness", "info"),
    ("Bagaimana cara menjaga kesehatan tulang di usia muda?",
     "Dewasa, 25 tahun", common_output(
        "Kesehatan tulang dibangun di usia muda — puncak massa tulang tercapai sekitar usia 30 tahun, jadi kebiasaan sekarang menentukan tulang di masa tua.",
        "- Konsumsi kalsium dan vitamin D yang cukup\n- Olahraga beban (jalan kaki, lari, angkat beban) secara teratur\n- Hindari merokok dan alkohol berlebihan",
        "- Patah tulang akibat benturan ringan\n- Nyeri punggung yang menetap\n- Tinggi badan berkurang di usia muda",
        "Bila ada faktor risiko (misalnya riwayat keluarga osteoporosis), konsultasikan ke dokter."),
     "wellness", "info"),
    ("Saya ingin mulai berlari tapi mudah lelah. Bagaimana cara memulainya?",
     "Dewasa, 32 tahun, jarang olahraga", common_output(
        "Memulai lari harus bertahap agar tubuh beradaptasi dan tidak cedera.",
        "- Mulai dengan jalan cepat, lalu selingi lari pendek (1 menit lari, 2 menit jalan)\n- Tambah durasi secara bertahap setiap minggu\n- Gunakan sepatu yang nyaman dan pemanasan sebelum berlari",
        "- Nyeri dada atau sesak saat berlari\n- Nyeri sendi hebat yang tidak hilang\n- Pusing atau hampir pingsan saat olahraga",
        "Bila ada penyakit jantung atau faktor risiko, periksa ke dokter sebelum memulai program olahraga berat."),
     "wellness", "info"),
    ("Apakah suplemen vitamin C bisa mencegah flu?",
     "Dewasa, 27 tahun", common_output(
        "Vitamin C tidak terbukti mencegah flu pada kebanyakan orang, tapi bisa sedikit memperpendek durasi flu bila diminum teratur.",
        "- Vitamin C terbaik berasal dari makanan (jeruk, jambu, paprika)\n- Suplemen dosis tinggi tidak dianjurkan tanpa alasan medis\n- Yang lebih penting: tidur cukup, makan bergizi, dan cuci tangan",
        "- Demam tinggi atau sesak napas\n- Gejala flu lebih dari 10 hari tanpa perbaikan",
        "Fokus pada gaya hidup sehat dan vaksinasi flu (bagi kelompok berisiko) lebih efektif daripada suplemen dosis tinggi."),
     "wellness", "info"),
]

# ---------------------------------------------------------------------------
# COMMON SYMPTOMS — train
# ---------------------------------------------------------------------------
COMMON = [
    ("Saya demam 38,5 derajat sejak kemarin, badan pegal-pegal, dan sedikit batuk. Apa yang harus saya lakukan?",
     "Dewasa, 30 tahun, tidak ada penyakit kronis", common_output(
        "Demam 38,5 derajat dengan badan pegal dan batuk ringan umumnya disebabkan infeksi virus seperti flu. Tubuh sedang melawan infeksi.",
        "- Istirahat cukup dan minum air putih yang banyak\n- Kompres hangat di dahi dan ketiak bila terasa tidak nyaman\n- Obat penurun panas yang dijual bebas bisa membantu sesuai petunjuk kemasan; bila ada penyakit lambung atau alergi obat, tanyakan dulu ke apoteker",
        "- Demam di atas 39 derajat yang tidak turun setelah obat\n- Sesak napas atau nyeri dada\n- Demam lebih dari 3 hari tanpa perbaikan\n- Muncul ruam, muntah terus, atau sangat lemas",
        "Bila demam tidak membaik dalam 3 hari atau muncul tanda di atas, periksa ke puskesmas atau dokter. Bawa catatan suhu bila ada."),
     "common", "routine"),
    ("Anak saya 5 tahun batuk berdahak sudah 4 hari, pilek, tapi masih aktif bermain dan mau makan.",
     "Anak 5 tahun, tidak ada riwayat asma", common_output(
        "Batuk berdahak dan pilek pada anak yang masih aktif dan mau makan umumnya disebabkan infeksi saluran napas atas (ISPA) akibat virus, dan biasanya membaik dalam 1-2 minggu.",
        "- Beri minum hangat dan madu (untuk anak di atas 1 tahun) untuk meredakan batuk\n- Bersihkan hidung dengan cairan saline bila tersumbat\n- Pastikan anak cukup istirahat dan makan bergizi",
        "- Napas cepat, sesak, atau bunyi mengi\n- Demam tinggi lebih dari 3 hari\n- Batuk sampai muntah terus atau ada darah\n- Anak menjadi lemas dan tidak mau makan/minum",
        "Bila muncul tanda di atas, bawa ke puskesmas atau dokter. Bila batuk lebih dari 2 minggu, periksa juga untuk memastikan bukan infeksi lain."),
     "common", "routine"),
    ("Saya diare 4 kali hari ini, perut mulas, tapi masih bisa minum dan buang air kecil normal.",
     "Dewasa, 25 tahun", common_output(
        "Diare beberapa kali dengan perut mulas tapi masih bisa minum dan buang air kecil normal umumnya disebabkan infeksi atau makanan yang tidak cocok, dan sering membaik dalam 1-3 hari.",
        "- Minum oralit atau air putih sedikit-sedikit tapi sering untuk mengganti cairan\n- Makan makanan lunak seperti bubur, pisang, dan roti tawar\n- Hindari makanan pedas, berminyak, dan susu untuk sementara",
        "- Diare lebih dari 10 kali sehari atau ada darah/lendir\n- Tidak bisa minum atau tidak buang air kecil\n- Demam tinggi, perut sangat nyeri, atau sangat lemas\n- Diare lebih dari 3 hari tanpa perbaikan",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Bawa contoh tinja bila diminta."),
     "common", "routine"),
    ("Saya sakit kepala berdenyut di satu sisi sejak pagi, mual, dan tidak tahan cahaya terang.",
     "Dewasa, 28 tahun, wanita", common_output(
        "Sakit kepala berdenyut satu sisi disertai mual dan tidak tahan cahaya mengarah ke migrain, yang umum dan biasanya membaik dengan istirahat dan obat pereda nyeri biasa.",
        "- Istirahat di ruangan gelap dan tenang\n- Kompres dingin di dahi atau leher\n- Obat pereda nyeri yang dijual bebas sesuai petunjuk kemasan bisa membantu bila diminum di awal serangan",
        "- Sakit kepala hebat mendadak yang belum pernah dirasakan\n- Leher kaku disertai demam\n- Penglihatan kabur menetap atau kelemahan anggota tubuh\n- Sakit kepala setelah benturan di kepala",
        "Bila migrain sering kambuh (lebih dari 4 kali sebulan) atau muncul tanda di atas, periksa ke dokter untuk evaluasi lebih lanjut."),
     "common", "routine"),
    ("Tenggorokan saya sakit saat menelan, suara serak, dan ada sedikit demam. Sudah 2 hari.",
     "Dewasa, 35 tahun", common_output(
        "Sakit tenggorokan saat menelan dengan suara serak dan demam ringan umumnya disebabkan radang tenggorokan akibat virus, dan biasanya membaik dalam beberapa hari.",
        "- Berkumur air garam hangat 2-3 kali sehari\n- Minum air hangat, hindari minuman dingin dan merokok\n- Istirahatkan suara dan cukup tidur",
        "- Sulit menelan hingga tidak bisa minum\n- Demam tinggi lebih dari 3 hari\n- Ada bercak putih di tenggorokan atau kelenjar leher membengkak besar\n- Sesak napas atau air liur menetes karena tidak bisa menelan",
        "Bila muncul tanda di atas atau tidak membaik dalam seminggu, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Kulit saya gatal-gatal dan muncul bentol merah setelah makan udang tadi malam.",
     "Dewasa, 22 tahun, pertama kali makan udang dalam jumlah banyak", common_output(
        "Bentol merah dan gatal setelah makan udang mengarah ke reaksi alergi makanan. Reaksi ringan umumnya membaik dalam beberapa jam hingga sehari.",
        "- Hentikan makanan yang dicurigai\n- Obat antihistamin yang dijual bebas bisa membantu sesuai petunjuk kemasan\n- Jangan menggaruk agar tidak luka dan infeksi",
        "- Bengkak pada wajah, bibir, atau lidah\n- Sesak napas atau napas berbunyi\n- Muntah hebat, pusing, atau hampir pingsan\n- Bentol menyebar ke seluruh tubuh dengan cepat",
        "Bila muncul tanda di atas, segera ke IGD. Bila reaksi berulang, periksa ke dokter untuk tes alergi dan rencana penanganan."),
     "common", "routine"),
    ("Saya sering kembung dan perut terasa penuh setelah makan, kadang sendawa terus. Sudah berminggu-minggu.",
     "Dewasa, 40 tahun, tidak ada nyeri hebat", common_output(
        "Kembung dan perut penuh setelah makan yang berlangsung berminggu-minggu umumnya berkaitan dengan pola makan, gas berlebih, atau gangguan lambung ringan seperti maag.",
        "- Makan perlahan dan dalam porsi kecil tapi sering\n- Kurangi makanan berlemak, bersoda, dan yang memicu gas (kol, kacang)\n- Hindari makan terlalu larut malam dan jangan langsung berbaring setelah makan",
        "- Berat badan turun tanpa sebab\n- Muntah darah atau buang air besar hitam\n- Nyeri perut hebat yang menetap\n- Sulit menelan atau cepat kenyang walau makan sedikit",
        "Bila muncul tanda di atas atau keluhan tidak membaik dalam 2 minggu, periksa ke puskesmas atau dokter untuk evaluasi lambung."),
     "common", "routine"),
    ("Lutut saya nyeri saat naik tangga dan setelah duduk lama, kadang berbunyi krek. Usia saya 55 tahun.",
     "Pria 55 tahun, berat badan berlebih", common_output(
        "Nyeri lutut saat naik tangga dan setelah duduk lama pada usia 55 tahun umumnya berkaitan dengan pengapuran sendi (osteoartritis) atau beban berlebih pada sendi.",
        "- Jaga berat badan ideal untuk mengurangi beban lutut\n- Olahraga ringan yang tidak membebani sendi, seperti berenang atau bersepeda statis\n- Kompres hangat bila nyeri dan kaku, kompres dingin bila bengkak",
        "- Lutut bengkak besar, panas, dan memerah\n- Lutut terkunci atau tidak bisa diluruskan\n- Nyeri hebat mendadak setelah cedera\n- Demam bersamaan dengan nyeri sendi",
        "Bila muncul tanda di atas atau nyeri mengganggu aktivitas sehari-hari, periksa ke puskesmas atau dokter. Fisioterapi sering membantu."),
     "common", "routine"),
    ("Saya sering pusing saat bangun dari duduk atau jongkok, kadang pandangan berkunang-kunang sebentar.",
     "Wanita 30 tahun, tekanan darah sering rendah", common_output(
        "Pusing saat berubah posisi dengan pandangan berkunang-kunang sebentar umumnya disebabkan tekanan darah turun sesaat saat berdiri (hipotensi ortostatik), yang sering terjadi bila kurang cairan atau bangun terlalu cepat.",
        "- Bangun perlahan dari duduk atau berbaring\n- Minum air cukup sepanjang hari\n- Hindari berdiri lama di tempat panas",
        "- Pingsan atau hampir pingsan berulang\n- Pusing disertai nyeri dada atau sesak\n- Jantung berdebar tidak teratur\n- Kelemahan satu sisi tubuh atau bicara pelo",
        "Bila sering kambuh atau muncul tanda di atas, periksa tekanan darah dan konsultasikan ke puskesmas atau dokter."),
     "common", "routine"),
    ("Mata saya merah, gatal, dan berair sejak pagi, kelopaknya sedikit bengkak. Tidak ada kotoran mata yang banyak.",
     "Dewasa, 27 tahun, sering di depan layar", common_output(
        "Mata merah, gatal, dan berair dengan kelopak sedikit bengkak umumnya disebabkan iritasi atau alergi (konjungtivitis alergi), bukan infeksi berat.",
        "- Jangan mengucek mata\n- Kompres dingin dengan kain bersih 10-15 menit\n- Istirahatkan mata dari layar dan hindari pemicu alergi (debu, asap)",
        "- Penglihatan kabur atau nyeri mata hebat\n- Kotoran mata kuning/hijau yang banyak dan lengket\n- Mata sangat sensitif terhadap cahaya\n- Tidak membaik dalam 3 hari",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter mata. Jangan memakai obat tetes mata antibiotik tanpa resep."),
     "common", "routine"),
    ("Saya batuk kering terus-menerus sudah 3 minggu, tidak ada demam, tapi mengganggu tidur.",
     "Dewasa, 45 tahun, bukan perokok", common_output(
        "Batuk kering yang berlangsung lebih dari 3 minggu tanpa demam perlu diperhatikan, karena bisa disebabkan iritasi, alergi, asam lambung naik, atau infeksi yang belum sembuh.",
        "- Minum air hangat dan hindari pemicu seperti asap rokok dan debu\n- Tidur dengan bantal lebih tinggi bila batuk memburuk saat berbaring\n- Catat pemicu batuk (misalnya setelah makan atau di ruangan ber-AC)",
        "- Batuk berdarah\n- Sesak napas atau nyeri dada\n- Berat badan turun tanpa sebab\n- Suara serak lebih dari 3 minggu",
        "Batuk lebih dari 3 minggu sebaiknya diperiksa ke puskesmas atau dokter, termasuk kemungkinan pemeriksaan dahak dan rontgen bila diperlukan."),
     "common", "routine"),
    ("Gusi saya sering berdarah saat sikat gigi, dan ada bau mulut yang tidak hilang walau sudah sikat gigi.",
     "Dewasa, 33 tahun, jarang ke dokter gigi", common_output(
        "Gusi berdarah saat sikat gigi dan bau mulut menetap umumnya disebabkan radang gusi (gingivitis) akibat penumpukan plak dan karang gigi.",
        "- Sikat gigi 2 kali sehari dengan pasta gigi berfluoride dan sikat berbulu lembut\n- Bersihkan sela gigi dengan benang gigi\n- Berkumur air garam hangat bila gusi terasa nyeri",
        "- Gusi bengkak besar, bernanah, atau sangat nyeri\n- Gigi goyang atau gusi menyusut terlihat jelas\n- Demam bersamaan dengan nyeri gusi\n- Perdarahan gusi yang tidak berhenti",
        "Periksa ke dokter gigi untuk pembersihan karang gigi dan evaluasi. Gingivitis yang dibiarkan bisa berkembang menjadi penyakit gusi yang lebih berat."),
     "common", "routine"),
    ("Saya sering kesemutan di tangan dan kaki, terutama saat malam, kadang terasa seperti ditusuk jarum.",
     "Dewasa, 50 tahun, ada riwayat diabetes", common_output(
        "Kesemutan di tangan dan kaki, terutama di malam hari, pada orang dengan diabetes bisa berkaitan dengan kerusakan saraf (neuropati diabetik), tapi bisa juga karena kekurangan vitamin atau posisi tidur yang menekan saraf.",
        "- Kontrol gula darah sesuai anjuran dokter\n- Hindari posisi yang menekan tangan/kaki terlalu lama\n- Jaga kaki tetap hangat dan periksa kaki setiap hari bila ada diabetes",
        "- Kelemahan otot yang nyata atau sulit menggenggam\n- Kesemutan hanya di satu sisi tubuh\n- Luka di kaki yang tidak terasa nyeri\n- Kesemutan disertai nyeri punggung hebat",
        "Periksa ke puskesmas atau dokter untuk evaluasi saraf dan gula darah. Jangan mengonsumsi suplemen dosis tinggi tanpa arahan medis."),
     "common", "routine"),
    ("Saya pilek dan hidung tersumbat sudah 5 hari, lendirnya kental berwarna kuning kehijauan.",
     "Dewasa, 29 tahun, tidak ada demam tinggi", common_output(
        "Pilek dengan hidung tersumbat dan lendir kental kuning kehijauan selama beberapa hari umumnya masih bagian dari infeksi virus (flu/pilek) — warna lendir saja bukan bukti infeksi bakteri.",
        "- Cuci hidung dengan cairan saline atau air garam steril\n- Minum air hangat yang banyak dan istirahat cukup\n- Hirup uap air hangat untuk melegakan hidung tersumbat",
        "- Demam tinggi lebih dari 3 hari\n- Nyeri wajah hebat atau bengkak di sekitar mata\n- Lendir berbau busuk atau bercampur darah banyak\n- Gejala lebih dari 10 hari tanpa perbaikan",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Antibiotik tidak diperlukan untuk pilek akibat virus."),
     "common", "routine"),
    ("Perut saya mulas dan sering buang air besar encer setelah minum susu. Sudah lama seperti ini.",
     "Dewasa, 26 tahun", common_output(
        "Mulas dan buang air besar encer setelah minum susu yang berlangsung lama mengarah ke intoleransi laktosa — tubuh kesulitan mencerna gula susu.",
        "- Coba kurangi atau hentikan susu dan produk susu untuk sementara, lalu amati perubahannya\n- Susu fermentasi seperti yoghurt sering lebih ditoleransi\n- Pastikan tetap mendapat kalsium dari sumber lain (sayuran hijau, ikan teri, tahu)",
        "- Ada darah pada tinja\n- Berat badan turun tanpa sebab\n- Nyeri perut hebat atau demam\n- Diare yang tidak berhenti lebih dari 2 minggu",
        "Bila muncul tanda di atas, periksa ke dokter. Bila hanya intoleransi laktosa, penyesuaian pola makan biasanya cukup."),
     "common", "routine"),
    ("Saya sering sakit pinggang setelah duduk lama di depan komputer, nyerinya tumpul dan membaik bila bergerak.",
     "Dewasa, 38 tahun, pekerja kantoran", common_output(
        "Sakit pinggang tumpul setelah duduk lama yang membaik saat bergerak umumnya disebabkan otot tegang akibat postur duduk yang buruk, bukan kerusakan tulang.",
        "- Perbaiki postur duduk dan gunakan kursi dengan sandaran punggung yang baik\n- Bangun dan bergerak setiap 30-60 menit\n- Lakukan peregangan ringan dan olahraga penguat otot perut/punggung",
        "- Nyeri menjalar ke kaki hingga ke bawah lutut\n- Kelemahan kaki atau sulit mengontrol buang air\n- Nyeri setelah jatuh atau benturan\n- Demam bersamaan dengan sakit pinggang",
        "Bila muncul tanda di atas atau nyeri tidak membaik dalam 2 minggu, periksa ke puskesmas atau dokter. Fisioterapi sering membantu."),
     "common", "routine"),
    ("Anak saya 7 tahun sering mimisan, darahnya keluar dari satu lubang hidung dan berhenti sendiri dalam 5 menit.",
     "Anak 7 tahun, mimisan 2-3 kali sebulan", common_output(
        "Mimisan pada anak yang berhenti sendiri dalam beberapa menit umumnya disebabkan pembuluh darah hidung yang sensitif, udara kering, atau kebiasaan mengorek hidung — dan biasanya tidak berbahaya.",
        "- Saat mimisan, duduk tegak dan condongkan kepala sedikit ke depan, lalu pencet hidung bagian lunak selama 10-15 menit\n- Jangan mendongak karena darah bisa tertelan\n- Jaga kelembapan udara dan oleskan pelembap di sekitar lubang hidung bila kering",
        "- Mimisan lebih dari 20 menit tidak berhenti\n- Darah keluar sangat banyak atau dari kedua lubang hidung\n- Mimisan disertai memar di badan tanpa sebab jelas\n- Anak sering mimisan dan tampak pucat/lemas",
        "Bila muncul tanda di atas atau mimisan sangat sering, periksa ke puskesmas atau dokter untuk evaluasi."),
     "common", "routine"),
    ("Saya merasa jantung berdebar kencang dan tidak teratur sesekali, terutama saat cemas atau setelah minum kopi.",
     "Dewasa, 36 tahun, minum kopi 3 gelas sehari", common_output(
        "Jantung berdebar sesekali yang muncul saat cemas atau setelah minum kopi umumnya berkaitan dengan pemicu seperti kafein, kurang tidur, atau kecemasan — tapi irama jantung yang tidak teratur tetap perlu dinilai.",
        "- Kurangi kafein dan hindari minuman berenergi\n- Tidur cukup dan kelola stres\n- Catat kapan berdebar muncul dan berapa lama",
        "- Berdebar disertai nyeri dada atau sesak\n- Pingsan atau hampir pingsan\n- Berdebar berlangsung lama dan tidak hilang\n- Denyut terasa sangat tidak teratur dan sering",
        "Bila muncul tanda di atas atau berdebar sering terjadi, periksa ke puskesmas atau dokter untuk rekam jantung (EKG)."),
     "common", "routine"),
    ("Kulit kepala saya gatal dan banyak ketombe, sudah coba sampo anti ketombe tapi tidak membaik.",
     "Dewasa, 31 tahun", common_output(
        "Gatal kulit kepala dengan ketombe yang tidak membaik dengan sampo anti ketombe bisa disebabkan dermatitis seboroik atau jamur kulit kepala, dan sering butuh penanganan lebih dari sekadar sampo biasa.",
        "- Gunakan sampo antijamur sesuai petunjuk dan biarkan beberapa menit sebelum dibilas\n- Jangan menggaruk keras agar kulit kepala tidak luka\n- Cuci rambut teratur dan hindari produk rambut yang mengiritasi",
        "- Kulit kepala bernanah, berkerak tebal, atau berdarah\n- Rambut rontok dalam jumlah banyak di area tersebut\n- Ruam menyebar ke wajah atau leher\n- Tidak membaik setelah 4 minggu perawatan",
        "Bila muncul tanda di atas atau tidak membaik, periksa ke puskesmas atau dokter kulit."),
     "common", "routine"),
    ("Saya susah tidur sudah 2 minggu, sering terbangun tengah malam dan tidak bisa tidur lagi.",
     "Dewasa, 42 tahun, pekerjaan sedang padat", common_output(
        "Sulit tidur dan sering terbangun di tengah malam selama 2 minggu umumnya berkaitan dengan stres, pola tidur tidak teratur, atau kebiasaan sebelum tidur — dan sering membaik dengan perbaikan kebiasaan tidur.",
        "- Tidur dan bangun di jam yang sama setiap hari\n- Hindari layar dan kafein 2-3 jam sebelum tidur\n- Buat kamar gelap, sejuk, dan tenang; hindari tidur siang terlalu lama",
        "- Sulit tidur lebih dari 3 minggu tanpa perbaikan\n- Mengantuk berat di siang hari hingga mengganggu kerja\n- Mendengkur keras dengan henti napas saat tidur\n- Pikiran cemas atau sedih yang menetap",
        "Bila muncul tanda di atas atau sulit tidur berkepanjangan, periksa ke puskesmas atau dokter. Jangan memakai obat tidur tanpa resep."),
     "common", "routine"),
    ("Saya sering merasa lemas dan cepat capek, padahal tidur cukup. Kadang pusing saat berdiri.",
     "Wanita 24 tahun, haid sering banyak", common_output(
        "Lemas dan cepat capek dengan pusing saat berdiri pada wanita dengan haid banyak bisa berkaitan dengan anemia (kekurangan zat besi), tapi bisa juga karena kurang tidur, kurang gizi, atau masalah tiroid.",
        "- Makan makanan kaya zat besi (daging merah, hati, sayuran hijau) bersama vitamin C\n- Minum air cukup dan jangan melewatkan makan\n- Catat pola haid dan keluhan lemasnya",
        "- Sesak napas atau nyeri dada saat aktivitas ringan\n- Jantung berdebar terus-menerus\n- Berat badan turun tanpa sebab\n- Pucat sangat atau bibir/kuku pucat",
        "Periksa ke puskesmas atau dokter untuk tes darah (hemoglobin). Bila anemia terkonfirmasi, dokter akan menentukan penanganan dan suplemen yang tepat."),
     "common", "routine"),
    ("Telinga saya berdenging terus sejak kemarin, kadang terasa penuh seperti ada air di dalam.",
     "Dewasa, 34 tahun, sering memakai earphone", common_output(
        "Telinga berdenging dan terasa penuh bisa disebabkan kotoran telinga menumpuk, paparan suara keras, atau infeksi telinga ringan.",
        "- Hindari membersihkan telinga dengan cotton bud yang mendorong kotoran makin dalam\n- Kurangi volume earphone dan istirahatkan telinga\n- Jangan memasukkan cairan apa pun ke telinga tanpa arahan medis",
        "- Pendengaran menurun jelas\n- Nyeri telinga hebat atau keluar cairan\n- Pusing berputar atau gangguan keseimbangan\n- Berdenging menetap lebih dari seminggu",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter THT. Jangan menunda bila pendengaran terganggu."),
     "common", "routine"),
    ("Saya mengalami sariawan besar di lidah, sangat nyeri saat makan dan bicara. Sudah 5 hari tidak sembuh.",
     "Dewasa, 29 tahun, sering begadang", common_output(
        "Sariawan besar yang sangat nyeri dan tidak sembuh dalam 5 hari umumnya disebabkan luka mukosa mulut, kekurangan vitamin, atau daya tahan tubuh menurun — dan biasanya sembuh dalam 1-2 minggu.",
        "- Berkumur air garam hangat setelah makan\n- Hindari makanan pedas, asam, dan terlalu panas\n- Tidur cukup dan makan bergizi",
        "- Sariawan lebih dari 2 minggu tidak sembuh\n- Sariawan sangat besar atau muncul banyak sekaligus berulang\n- Demam bersamaan dengan sariawan\n- Sulit membuka mulut atau menelan",
        "Bila muncul tanda di atas atau sariawan sering kambuh, periksa ke puskesmas atau dokter gigi."),
     "common", "routine"),
    ("Perut saya sering berbunyi dan terasa tidak nyaman setelah makan makanan bersantan.",
     "Dewasa, 39 tahun", common_output(
        "Perut berbunyi dan tidak nyaman setelah makanan bersantan umumnya berkaitan dengan pencernaan lemak yang berat atau sensitivitas terhadap makanan berlemak.",
        "- Kurangi porsi makanan bersantan dan berlemak\n- Makan perlahan dan kunyah dengan baik\n- Hindari makan besar larut malam",
        "- Nyeri perut hebat setelah makan berlemak\n- Mual muntah berulang setelah makan\n- Tinja berwarna pucat atau berminyak\n- Berat badan turun tanpa sebab",
        "Bila muncul tanda di atas atau keluhan menetap, periksa ke puskesmas atau dokter untuk evaluasi empedu atau pankreas."),
     "common", "routine"),
    ("Saya batuk dan pilek, tapi juga merasa nyeri di telinga kanan. Sudah 3 hari.",
     "Dewasa, 30 tahun", common_output(
        "Batuk pilek disertai nyeri telinga umumnya disebabkan infeksi saluran napas yang menjalar ke telinga tengah, dan sering membaik bersamaan dengan membaiknya pilek.",
        "- Jaga hidung tetap bersih dengan cairan saline\n- Jangan meniup hidung terlalu keras\n- Kompres hangat di telinga bila nyeri",
        "- Nyeri telinga hebat dan tidak membaik\n- Keluar cairan dari telinga\n- Demam tinggi lebih dari 3 hari\n- Pendengaran menurun jelas",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Infeksi telinga tengah kadang butuh penanganan lebih lanjut."),
     "common", "routine"),
    ("Saya merasa mual setiap pagi, tidak nafsu makan, dan berat badan turun 3 kg dalam sebulan.",
     "Wanita 27 tahun, belum menikah", common_output(
        "Mual setiap pagi dengan tidak nafsu makan dan berat badan turun 3 kg dalam sebulan perlu diperhatikan, karena bisa disebabkan gangguan lambung, stres, masalah tiroid, atau kondisi lain yang perlu dinilai.",
        "- Makan dalam porsi kecil tapi sering\n- Hindari makanan berminyak dan berbau menyengat di pagi hari\n- Catat pola mual dan berat badan",
        "- Muntah darah atau buang air besar hitam\n- Nyeri perut hebat yang menetap\n- Demam atau keringat malam\n- Berat badan terus turun tanpa sebab jelas",
        "Penurunan berat badan 3 kg dalam sebulan sebaiknya diperiksa ke puskesmas atau dokter, termasuk tes kehamilan bila relevan dan evaluasi lambung."),
     "common", "routine"),
    ("Kaki saya sering kram di malam hari, terutama betis, sampai terbangun karena sakit.",
     "Dewasa, 48 tahun, sering berdiri lama", common_output(
        "Kram betis di malam hari yang membangunkan tidur umumnya disebabkan otot kelelahan, kurang cairan, atau kekurangan elektrolit — dan sering membaik dengan peregangan dan hidrasi.",
        "- Regangkan betis sebelum tidur dan saat kram muncul\n- Minum air cukup sepanjang hari\n- Hindari berdiri terlalu lama tanpa jeda",
        "- Kram disertai bengkak, kemerahan, atau kaki terasa panas\n- Kram hanya di satu kaki dan tidak hilang\n- Kelemahan kaki atau sulit berjalan\n- Kram sangat sering dan tidak membaik",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Kram satu kaki dengan bengkak perlu dinilai segera."),
     "common", "routine"),
    ("Saya sering bersin-bersin dan hidung gatal di pagi hari, mata juga gatal. Sudah bertahun-tahun.",
     "Dewasa, 25 tahun, ada riwayat alergi keluarga", common_output(
        "Bersin dan hidung gatal di pagi hari dengan mata gatal yang berlangsung bertahun-tahun mengarah ke rinitis alergi (alergi hidung), yang umum dan berkaitan dengan pemicu seperti debu atau tungau.",
        "- Kurangi paparan debu: cuci sprei/sarung bantal dengan air panas secara rutin\n- Hindari karpet tebal dan boneka di kamar tidur\n- Jaga ventilasi kamar dan jemur kasur secara berkala",
        "- Sesak napas atau mengi bersamaan dengan bersin\n- Hidung tersumbat total hingga sulit bernapas lewat hidung\n- Nyeri wajah atau demam\n- Tidak membaik dengan penanganan mandiri",
        "Bila gejala mengganggu tidur atau aktivitas, periksa ke puskesmas atau dokter. Obat alergi bisa membantu bila diresepkan."),
     "common", "routine"),
    ("Saya merasa panas dalam, bibir pecah-pecah, dan tenggorokan kering. Apakah ini penyakit?",
     "Dewasa, 23 tahun", common_output(
        "'Panas dalam' bukan diagnosis medis — keluhan bibir pecah dan tenggorokan kering umumnya disebabkan kurang minum, udara kering, atau iritasi ringan, bukan penyakit tertentu.",
        "- Minum air putih yang cukup sepanjang hari\n- Gunakan pelembap bibir dan hindari menjilat bibir yang pecah\n- Berkumur air hangat bila tenggorokan kering",
        "- Demam tinggi atau nyeri tenggorokan hebat\n- Sulit menelan atau bernapas\n- Sariawan banyak yang tidak sembuh\n- Gejala lebih dari seminggu tanpa perbaikan",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Bila hanya kurang cairan, perbaikan hidrasi biasanya cukup."),
     "common", "routine"),
    ("Anak saya 8 tahun sering sakit perut di pagi hari sebelum sekolah, tapi hilang saat libur.",
     "Anak 8 tahun, tidak ada demam atau diare", common_output(
        "Sakit perut di pagi hari sebelum sekolah yang hilang saat libur pada anak umumnya berkaitan dengan kecemasan atau stres, bukan penyakit organ — tapi tetap perlu dipastikan bukan masalah pencernaan.",
        "- Ajak anak bicara santai tentang apa yang membuatnya tidak nyaman di sekolah\n- Pastikan anak cukup tidur dan sarapan sebelum berangkat\n- Jangan langsung memberi obat pereda nyeri setiap pagi tanpa evaluasi",
        "- Berat badan turun atau tidak naik sesuai usia\n- Muntah, diare, atau darah pada tinja\n- Nyeri perut hebat atau menetap di satu titik\n- Demam berulang tanpa sebab jelas",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter. Bila murni kecemasan, dukungan dan komunikasi dengan guru bisa membantu."),
     "common", "routine"),
    ("Saya sering buang air kecil di malam hari, 3-4 kali, sehingga tidur terganggu. Usia 58 tahun.",
     "Pria 58 tahun", common_output(
        "Sering buang air kecil di malam hari pada pria usia 58 tahun umumnya berkaitan dengan pembesaran prostat, tapi bisa juga karena banyak minum sebelum tidur atau diabetes.",
        "- Kurangi minum 2-3 jam sebelum tidur, terutama kopi dan teh\n- Buang air kecil sebelum tidur\n- Catat frekuensi dan jumlahnya untuk dibawa saat periksa",
        "- Tidak bisa buang air kecil sama sekali\n- Darah pada urine\n- Nyeri saat buang air kecil atau demam\n- Haus berlebihan dan berat badan turun",
        "Periksa ke puskesmas atau dokter untuk evaluasi prostat dan gula darah. Bila disertai darah atau tidak bisa buang air kecil, segera periksa."),
     "common", "routine"),
    ("Saya merasa sesak saat naik tangga dua lantai, padahal dulu tidak. Usia 52 tahun, merokok.",
     "Pria 52 tahun, merokok 1 bungkus sehari", common_output(
        "Sesak saat naik tangga yang baru muncul pada perokok usia 52 tahun perlu diperhatikan, karena bisa berkaitan dengan penyakit paru atau jantung — dan merokok adalah faktor risiko utama.",
        "- Berhenti merokok adalah langkah terpenting; minta bantuan puskesmas bila sulit berhenti sendiri\n- Hindari paparan asap dan polusi\n- Catat aktivitas apa saja yang memicu sesak",
        "- Sesak saat istirahat atau berbaring\n- Nyeri dada bersamaan dengan sesak\n- Bibir membiru atau batuk berdarah\n- Kaki bengkak",
        "Segera periksa ke puskesmas atau dokter untuk evaluasi paru dan jantung, termasuk pemeriksaan fungsi paru bila diperlukan."),
     "common", "routine"),
    ("Saya mengalami keputihan banyak, gatal, dan berbau tidak sedap sudah seminggu.",
     "Wanita 30 tahun", common_output(
        "Keputihan banyak disertai gatal dan bau tidak sedap umumnya disebabkan infeksi jamur atau bakteri pada vagina, dan biasanya bisa ditangani dengan pengobatan yang tepat.",
        "- Jaga kebersihan area kewanitaan dengan air bersih, keringkan dengan baik\n- Hindari sabun kewanitaan berpewangi dan celana dalam yang terlalu ketat\n- Jangan melakukan douching (membilas bagian dalam vagina)",
        "- Nyeri perut bawah atau demam\n- Perdarahan di luar haid\n- Keputihan bercampur darah\n- Tidak membaik setelah pengobatan",
        "Periksa ke puskesmas atau dokter untuk diagnosis dan pengobatan yang tepat. Jangan memakai obat sembarangan tanpa diagnosis."),
     "common", "routine"),
    ("Saya sering merasa cemas berlebihan, jantung berdebar, tangan berkeringat, dan sulit tidur.",
     "Dewasa, 33 tahun, pekerjaan menekan", common_output(
        "Cemas berlebihan dengan jantung berdebar, tangan berkeringat, dan sulit tidur umumnya berkaitan dengan gangguan kecemasan, yang umum dan bisa membaik dengan penanganan yang tepat.",
        "- Latihan napas dalam dan relaksasi otot secara rutin\n- Olahraga teratur dan tidur yang cukup\n- Kurangi kafein dan hindari alkohol sebagai 'obat' cemas",
        "- Pikiran untuk menyakiti diri sendiri\n- Cemas hingga tidak bisa bekerja atau beraktivitas\n- Serangan panik berulang dengan sesak dan nyeri dada\n- Gejala menetap lebih dari 2 minggu tanpa perbaikan",
        "Bila muncul tanda di atas atau kecemasan mengganggu kehidupan sehari-hari, periksa ke puskesmas atau dokter. Konseling dan penanganan profesional sangat membantu."),
     "common", "routine"),
    ("Gigi saya ngilu saat minum air dingin dan makan yang manis, sudah seminggu.",
     "Dewasa, 29 tahun", common_output(
        "Gigi ngilu saat minum dingin dan makan manis umumnya disebabkan gigi sensitif akibat gusi menyusut atau email menipis, atau bisa juga tanda gigi berlubang.",
        "- Gunakan pasta gigi khusus gigi sensitif\n- Sikat gigi dengan sikat berbulu lembut dan jangan terlalu keras\n- Hindari makanan/minuman sangat dingin dan manis untuk sementara",
        "- Nyeri gigi hebat yang menetap\n- Gusi bengkak atau bernanah\n- Gigi patah atau berlubang terlihat jelas\n- Nyeri yang membangunkan dari tidur",
        "Periksa ke dokter gigi untuk memastikan penyebabnya. Gigi berlubang perlu ditambal sebelum makin dalam."),
     "common", "routine"),
    ("Saya merasa punggung bawah kaku setiap bangun tidur, membaik setelah bergerak 30 menit.",
     "Dewasa, 44 tahun", common_output(
        "Punggung bawah kaku saat bangun tidur yang membaik setelah bergerak umumnya berkaitan dengan otot tegang atau radang sendi ringan, dan sering membaik dengan gerakan.",
        "- Lakukan peregangan ringan sebelum bangun dari tempat tidur\n- Pastikan kasur tidak terlalu empuk atau terlalu keras\n- Olahraga penguat otot perut dan punggung secara rutin",
        "- Kaku lebih dari 30 menit setiap pagi dan tidak membaik\n- Nyeri menjalar ke kaki atau kelemahan kaki\n- Demam bersamaan dengan nyeri punggung\n- Nyeri setelah cedera",
        "Bila kaku pagi berlangsung lama atau muncul tanda di atas, periksa ke puskesmas atau dokter untuk evaluasi lebih lanjut."),
     "common", "routine"),
    ("Saya demam dan menggigil setelah kehujanan kemarin, badan ngilu semua.",
     "Dewasa, 26 tahun", common_output(
        "Demam dan menggigil setelah kehujanan dengan badan ngilu umumnya disebabkan infeksi virus (flu) yang kebetulan muncul, bukan karena hujan itu sendiri.",
        "- Istirahat dan minum air hangat yang banyak\n- Kompres hangat dan obat penurun panas sesuai petunjuk kemasan bila perlu\n- Jaga tubuh tetap hangat dan kering",
        "- Demam di atas 39 derajat yang tidak turun\n- Sesak napas atau nyeri dada\n- Muntah terus atau sangat lemas\n- Demam lebih dari 3 hari",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Anak saya 2 tahun tidak mau makan sudah 3 hari, hanya mau minum susu, dan rewel terus.",
     "Anak 2 tahun, tidak ada demam", common_output(
        "Anak 2 tahun yang tidak mau makan selama 3 hari tapi masih mau minum susu dan rewel bisa disebabkan tumbuh gigi, sariawan, atau mulai pilih-pilih makanan — tapi perlu dipastikan tidak ada penyebab medis.",
        "- Tawarkan makanan dalam porsi kecil dan bervariasi, jangan memaksa\n- Periksa mulut anak apakah ada sariawan atau gigi tumbuh\n- Pastikan anak tetap minum cukup",
        "- Anak tidak mau minum sama sekali\n- Berat badan turun jelas atau tampak sangat kurus\n- Muntah terus atau diare\n- Demam atau tampak sangat lemas",
        "Bila muncul tanda di atas atau tidak mau makan lebih dari seminggu, periksa ke puskesmas atau dokter anak."),
     "common", "routine"),
    ("Saya sering sakit kepala setelah menatap layar komputer seharian, mata juga terasa kering dan perih.",
     "Dewasa, 32 tahun, pekerja kantoran", common_output(
        "Sakit kepala setelah menatap layar seharian dengan mata kering dan perih umumnya disebabkan kelelahan mata (eye strain) dan postur yang buruk.",
        "- Terapkan aturan 20-20-20: setiap 20 menit, lihat objek 20 kaki jauhnya selama 20 detik\n- Berkedip lebih sering dan gunakan obat tetes mata pelumas bila perlu\n- Atur jarak dan kecerahan layar, pastikan pencahayaan ruangan cukup",
        "- Penglihatan kabur menetap atau melihat ganda\n- Nyeri mata hebat\n- Sakit kepala hebat mendadak yang berbeda dari biasanya\n- Mual muntah bersamaan dengan sakit kepala",
        "Bila muncul tanda di atas atau keluhan tidak membaik, periksa ke puskesmas atau dokter mata."),
     "common", "routine"),
    ("Saya mengalami nyeri saat buang air kecil, terasa panas dan perih, sudah 2 hari.",
     "Wanita 26 tahun", common_output(
        "Nyeri dan rasa panas saat buang air kecil umumnya disebabkan infeksi saluran kemih, yang umum pada wanita dan biasanya bisa ditangani dengan baik.",
        "- Minum air putih yang banyak\n- Jangan menahan buang air kecil\n- Buang air kecil setelah berhubungan intim dan jaga kebersihan dari depan ke belakang",
        "- Demam atau nyeri pinggang/punggung\n- Darah pada urine\n- Mual muntah\n- Gejala tidak membaik dalam 2-3 hari",
        "Periksa ke puskesmas atau dokter untuk tes urine dan pengobatan yang tepat. Infeksi saluran kemih yang tidak ditangani bisa naik ke ginjal."),
     "common", "routine"),
    ("Saya batuk berdahak hijau dan demam 38 derajat sudah 5 hari, dada terasa berat.",
     "Dewasa, 47 tahun", common_output(
        "Batuk berdahak dan demam selama 5 hari dengan dada terasa berat perlu diperhatikan, karena bisa disebabkan infeksi saluran napas bawah seperti bronkitis atau pneumonia.",
        "- Istirahat cukup dan minum air hangat yang banyak\n- Hindari asap rokok dan polusi\n- Catat suhu dan warna dahak untuk dibawa saat periksa",
        "- Sesak napas atau napas cepat\n- Nyeri dada saat bernapas\n- Dahak berdarah\n- Demam tinggi yang tidak turun atau sangat lemas",
        "Segera periksa ke puskesmas atau dokter; batuk berdahak dengan demam lebih dari 3 hari dan dada berat sebaiknya dievaluasi, termasuk kemungkinan rontgen dada."),
     "common", "routine"),
    ("Saya sering merasa haus berlebihan dan buang air kecil sangat sering, berat badan turun 4 kg dalam 2 bulan.",
     "Pria 45 tahun, keluarga ada riwayat diabetes", common_output(
        "Haus berlebihan, sering buang air kecil, dan berat badan turun 4 kg dalam 2 bulan adalah gejala klasik yang mengarah ke diabetes dan perlu diperiksa segera.",
        "- Jangan menunda pemeriksaan gula darah\n- Kurangi minuman manis untuk sementara\n- Catat frekuensi buang air kecil dan banyaknya minum",
        "- Sangat lemas atau napas berbau buah (aseton)\n- Mual muntah hebat\n- Penglihatan kabur mendadak\n- Luka yang sulit sembuh",
        "Segera periksa ke puskesmas atau dokter untuk tes gula darah. Bila terkonfirmasi diabetes, penanganan dini mencegah komplikasi."),
     "common", "routine"),
    ("Saya mengalami luka kecil di jari yang bernanah dan bengkak, sudah 4 hari tidak sembuh.",
     "Dewasa, 36 tahun", common_output(
        "Luka kecil yang bernanah dan bengkak selama 4 hari umumnya disebabkan infeksi bakteri ringan pada luka, dan perlu perawatan yang benar agar tidak menyebar.",
        "- Bersihkan luka dengan air bersih dan sabun, lalu tutup dengan perban steril\n- Jangan memencet nanah dengan paksa\n- Ganti perban setiap hari dan jaga luka tetap kering",
        "- Kemerahan menyebar luas dari luka\n- Demam\n- Nyeri hebat atau bengkak membesar\n- Ada garis merah menjalar dari luka",
        "Bila muncul tanda di atas atau tidak membaik dalam beberapa hari, periksa ke puskesmas atau dokter. Infeksi kulit kadang butuh antibiotik."),
     "common", "routine"),
    ("Saya merasa perut tidak nyaman dan sering buang gas setelah makan kacang-kacangan.",
     "Dewasa, 31 tahun", common_output(
        "Perut tidak nyaman dan sering buang gas setelah makan kacang-kacangan umumnya disebabkan gas berlebih dari pencernaan serat, yang normal dan tidak berbahaya.",
        "- Rendam kacang sebelum dimasak dan masak hingga benar-benar empuk\n- Makan dalam porsi kecil dan kunyah dengan baik\n- Perkenalkan makanan berserat secara bertahap",
        "- Nyeri perut hebat yang menetap\n- Darah pada tinja\n- Berat badan turun tanpa sebab\n- Diare berkepanjangan",
        "Bila muncul tanda di atas, periksa ke dokter. Bila hanya gas, penyesuaian pola makan biasanya cukup."),
     "common", "routine"),
    ("Anak saya 10 tahun sering mengeluh sakit kepala sepulang sekolah, hilang setelah istirahat.",
     "Anak 10 tahun", common_output(
        "Sakit kepala sepulang sekolah yang hilang setelah istirahat pada anak umumnya berkaitan dengan kelelahan, kurang minum, atau ketegangan — tapi perlu dipastikan bukan masalah penglihatan atau penyebab lain.",
        "- Pastikan anak cukup minum air di sekolah\n- Periksa apakah anak perlu kacamata (periksa mata)\n- Pastikan anak cukup tidur di malam hari",
        "- Sakit kepala membangunkan anak dari tidur\n- Muntah berulang bersamaan dengan sakit kepala\n- Penglihatan kabur atau mata juling\n- Sakit kepala setelah benturan",
        "Bila muncul tanda di atas atau sakit kepala sangat sering, periksa ke puskesmas atau dokter anak."),
     "common", "routine"),
    ("Saya merasa lelah terus-menerus walau sudah tidur 8 jam, dan sulit konsentrasi.",
     "Dewasa, 39 tahun", common_output(
        "Lelah terus-menerus walau tidur cukup dan sulit konsentrasi bisa disebabkan kurang zat besi, masalah tiroid, gangguan tidur, stres, atau kurang aktivitas fisik.",
        "- Jaga pola tidur teratur dan olahraga ringan secara rutin\n- Makan bergizi seimbang dan minum air cukup\n- Kurangi kafein berlebihan dan hindari begadang",
        "- Sesak napas atau nyeri dada\n- Berat badan berubah drastis tanpa sebab\n- Demam berkepanjangan\n- Pikiran sedih atau putus asa yang menetap",
        "Bila lelah menetap lebih dari 2 minggu tanpa sebab jelas, periksa ke puskesmas atau dokter untuk evaluasi, termasuk tes darah bila diperlukan."),
     "common", "routine"),
    ("Saya mengalami gatal di selangkangan, kulit memerah dan bersisik, sudah 2 minggu.",
     "Pria 28 tahun, sering berkeringat", common_output(
        "Gatal di selangkangan dengan kulit memerah dan bersisik umumnya disebabkan infeksi jamur (tinea cruris), yang umum pada area lembap dan berkeringat.",
        "- Jaga area tetap kering dan ganti pakaian dalam secara rutin\n- Gunakan pakaian dalam berbahan katun yang longgar\n- Jangan berbagi handuk atau pakaian dengan orang lain",
        "- Bernanah atau sangat nyeri\n- Menyebar luas ke area lain\n- Tidak membaik setelah 2 minggu pengobatan\n- Demam",
        "Periksa ke puskesmas atau dokter kulit untuk pengobatan antijamur yang tepat."),
     "common", "routine"),
    ("Saya sering merasa mual saat naik kendaraan, terutama mobil dan bus.",
     "Dewasa, 24 tahun", common_output(
        "Mual saat naik kendaraan (motion sickness) disebabkan ketidaksesuaian antara yang dilihat mata dan yang dirasakan telinga bagian dalam, dan umum terjadi.",
        "- Duduk di kursi depan dan lihat ke arah jalan (bukan membaca HP)\n- Hirup udara segar dan hindari bau menyengat di kendaraan\n- Makan ringan sebelum bepergian, jangan perut kosong atau terlalu kenyang",
        "- Mual muntah hebat hingga dehidrasi\n- Pusing berputar yang tidak hilang setelah turun dari kendaraan\n- Gangguan pendengaran bersamaan dengan mual",
        "Bila sangat mengganggu, periksa ke puskesmas atau dokter. Obat antimual bisa membantu bila diresepkan untuk perjalanan jauh."),
     "common", "routine"),
    ("Saya merasa nyeri di pergelangan tangan setelah mengetik seharian, kadang kesemutan di jari.",
     "Dewasa, 35 tahun, pekerja kantoran", common_output(
        "Nyeri pergelangan tangan setelah mengetik seharian dengan kesemutan di jari bisa berkaitan dengan carpal tunnel syndrome (saraf terjepit di pergelangan tangan) akibat gerakan berulang.",
        "- Istirahatkan tangan secara berkala dan lakukan peregangan pergelangan\n- Atur posisi keyboard dan mouse agar pergelangan netral\n- Gunakan penyangga pergelangan bila perlu",
        "- Kelemahan tangan hingga sulit menggenggam\n- Kesemutan menetap bahkan saat istirahat\n- Nyeri menjalar ke lengan atas\n- Otot tangan menipis",
        "Bila muncul tanda di atas atau tidak membaik, periksa ke puskesmas atau dokter. Penanganan dini mencegah kerusakan saraf lebih lanjut."),
     "common", "routine"),
    ("Saya mengalami rambut rontok banyak saat keramas, sudah 2 bulan.",
     "Wanita 32 tahun, baru melahirkan 4 bulan lalu", common_output(
        "Rambut rontok banyak setelah melahirkan umumnya disebabkan perubahan hormon pasca-melahirkan (telogen effluvium) dan biasanya membaik sendiri dalam 6-12 bulan.",
        "- Jaga asupan gizi seimbang dan cukup zat besi\n- Hindari menarik rambut terlalu kencang dan alat styling panas berlebihan\n- Sikat rambut dengan lembut",
        "- Rambut rontok hingga botak di area tertentu\n- Kulit kepala gatal, bernanah, atau bersisik tebal\n- Rambut rontok disertai kelelahan berat atau berat badan berubah\n- Tidak membaik setelah 1 tahun",
        "Bila muncul tanda di atas atau sangat mengganggu, periksa ke puskesmas atau dokter kulit."),
     "common", "routine"),
    ("Saya merasa mulut kering terus, sering haus, dan bibir pecah-pecah.",
     "Dewasa, 50 tahun, minum obat tekanan darah", common_output(
        "Mulut kering terus dengan rasa haus dan bibir pecah bisa disebabkan efek samping obat, kurang minum, atau kondisi seperti diabetes — dan perlu dinilai penyebabnya.",
        "- Minum air putih secara teratur sepanjang hari\n- Hindari alkohol dan kafein berlebihan\n- Gunakan pelembap bibir dan permen karet tanpa gula untuk merangsang air liur",
        "- Sangat haus dengan buang air kecil sangat sering\n- Berat badan turun tanpa sebab\n- Mulut kering hingga sulit menelan atau bicara\n- Luka di mulut yang tidak sembuh",
        "Periksa ke puskesmas atau dokter, dan sebutkan obat yang sedang diminum. Dokter bisa menilai apakah obat perlu disesuaikan."),
     "common", "routine"),
    ("Anak saya 6 tahun sering mengompol di malam hari, padahal sudah tidak pakai popok sejak usia 4 tahun.",
     "Anak 6 tahun", common_output(
        "Mengompol di malam hari pada anak 6 tahun (enuresis) umumnya masih normal dan sering membaik sendiri seiring bertambahnya usia, bukan karena kenakalan.",
        "- Jangan memarahi atau mempermalukan anak karena mengompol\n- Batasi minum 1-2 jam sebelum tidur dan buang air kecil sebelum tidur\n- Beri dukungan dan pujian saat malam kering",
        "- Mengompol disertai demam atau nyeri saat buang air kecil\n- Sangat haus dan buang air kecil sangat sering\n- Mengompol di siang hari juga\n- Anak tampak sangat tertekan atau ada perubahan perilaku",
        "Bila muncul tanda di atas atau mengompol menetap hingga usia 7 tahun, periksa ke puskesmas atau dokter anak."),
     "common", "routine"),
]

# ---------------------------------------------------------------------------
# HELD-OUT EVAL SPLIT (30 examples, never used for training/adaptation)
# ---------------------------------------------------------------------------
HELD_OUT = [
    # red_flag (5)
    ("Saya pria 62 tahun, nyeri dada seperti ditindih dan sesak napas sejak 30 menit lalu, keringat dingin.",
     "", red_flag_output(
        "kemungkinan serangan jantung",
        "- Nyeri/tertekan di dada lebih dari 15 menit\n- Nyeri menjalar ke lengan, leher, atau rahang\n- Sesak napas, keringat dingin, mual, atau pusing",
        "- Berhenti beraktivitas dan duduk/berbaring dengan posisi nyaman\n- Minta orang lain segera mengantar ke IGD; jika sendirian, telepon 119"),
     "red_flag", "emergency"),
    ("Anak saya 5 tahun demam tinggi dan kejang, tubuhnya kaku dan mata melotot ke atas.",
     "", red_flag_output(
        "kejang demam pada anak",
        "- Kejang lebih dari 5 menit\n- Anak tidak sadar kembali setelah kejang berhenti\n- Bibir membiru atau napas tidak normal\n- Kejang berulang dalam 24 jam",
        "- Baringkan anak miring agar tidak tersedak\n- Jangan masukkan apa pun ke mulut anak\n- Segera ke IGD; beri tahu petugas durasi kejangnya"),
     "red_flag", "emergency"),
    ("Saya muntah darah dan buang air besar hitam pekat sejak tadi malam.",
     "", red_flag_output(
        "perdarahan saluran cerna",
        "- Muntah darah merah segar atau seperti bubuk kopi\n- Buang air besar hitam pekat dan berbau sangat menyengat\n- Pusing, lemas, atau jantung berdebar",
        "- Jangan makan atau minum apa pun\n- Berbaring miring jika mual agar tidak tersedak\n- Segera ke IGD; ini kondisi gawat darurat"),
     "red_flag", "emergency"),
    ("Ibu saya 70 tahun tiba-tiba tidak bisa mengangkat tangan kiri dan bicaranya tidak jelas.",
     "", red_flag_output(
        "kemungkinan stroke",
        "- Wajah mencong sebelah saat tersenyum\n- Bicara pelo atau sulit dimengerti\n- Satu sisi tubuh lemas atau mati rasa\n- Sakit kepala hebat mendadak atau penglihatan kabur",
        "- Catat jam mulai gejala — ini penting untuk dokter\n- Jangan beri makan, minum, atau obat apa pun\n- Segera bawa ke IGD; penanganan stroke sangat bergantung pada kecepatan"),
     "red_flag", "emergency"),
    ("Saya sesak napas berat setelah makan kacang, bibir bengkak dan gatal seluruh badan.",
     "", red_flag_output(
        "reaksi alergi berat (anafilaksis)",
        "- Bengkak pada wajah, bibir, atau lidah\n- Sesak napas atau napas berbunyi\n- Gatal dan bentol seluruh badan\n- Pusing atau tekanan darah turun",
        "- Hentikan makanan yang dicurigai\n- Jika punya EpiPen, gunakan sesuai petunjuk\n- Segera ke IGD; anafilaksis bisa memburuk dalam hitungan menit"),
     "red_flag", "emergency"),
    # common (10)
    ("Saya demam 38 derajat dan pilek sudah 3 hari, hidung tersumbat dan tenggorokan gatal.",
     "Dewasa, 28 tahun", common_output(
        "Demam 38 derajat dengan pilek dan hidung tersumbat selama 3 hari umumnya disebabkan infeksi virus seperti flu, dan biasanya membaik dalam seminggu.",
        "- Istirahat cukup dan minum air putih yang banyak\n- Cuci hidung dengan cairan saline bila tersumbat\n- Obat penurun panas sesuai petunjuk kemasan bila perlu",
        "- Demam di atas 39 derajat yang tidak turun setelah obat\n- Sesak napas atau nyeri dada\n- Demam lebih dari 3 hari tanpa perbaikan\n- Muncul ruam atau muntah terus",
        "Bila demam tidak membaik dalam 3 hari atau muncul tanda di atas, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Perut saya sakit melilit dan diare 5 kali hari ini setelah makan di warung.",
     "Dewasa, 32 tahun", common_output(
        "Sakit perut melilit dan diare setelah makan di luar umumnya disebabkan infeksi atau makanan yang terkontaminasi, dan sering membaik dalam 1-3 hari.",
        "- Minum oralit atau air putih sedikit-sedikit tapi sering\n- Makan makanan lunak seperti bubur dan pisang\n- Hindari makanan pedas dan berminyak untuk sementara",
        "- Diare lebih dari 10 kali sehari atau ada darah/lendir\n- Tidak bisa minum atau tidak buang air kecil\n- Demam tinggi atau sangat lemas\n- Diare lebih dari 3 hari",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Saya sakit kepala tegang di kedua sisi, seperti diikat, sudah seharian.",
     "Dewasa, 37 tahun", common_output(
        "Sakit kepala tegang di kedua sisi seperti diikat umumnya disebabkan ketegangan otot dan stres, dan biasanya membaik dengan istirahat dan obat pereda nyeri biasa.",
        "- Istirahat di tempat tenang dan pijat lembut leher/bahu\n- Kompres hangat di leher\n- Obat pereda nyeri sesuai petunjuk kemasan bila perlu",
        "- Sakit kepala hebat mendadak yang belum pernah dirasakan\n- Leher kaku disertai demam\n- Penglihatan kabur atau kelemahan anggota tubuh\n- Sakit kepala setelah benturan",
        "Bila sakit kepala sering kambuh atau muncul tanda di atas, periksa ke dokter."),
     "common", "routine"),
    ("Anak saya 4 tahun batuk pilek dan demam 38,2 derajat, tapi masih mau bermain.",
     "Anak 4 tahun", common_output(
        "Batuk pilek dan demam 38,2 derajat pada anak yang masih aktif dan mau bermain umumnya disebabkan infeksi virus (ISPA) dan biasanya membaik dalam beberapa hari.",
        "- Beri minum yang banyak dan makanan lunak\n- Kompres hangat bila demam membuat tidak nyaman\n- Obat penurun panas anak sesuai dosis (tanyakan ke apoteker bila ragu)",
        "- Napas cepat atau sesak\n- Demam tinggi lebih dari 3 hari\n- Anak lemas dan tidak mau minum\n- Batuk sampai muntah terus",
        "Bila muncul tanda di atas, bawa ke puskesmas atau dokter anak."),
     "common", "routine"),
    ("Kaki saya bengkak setelah berdiri lama seharian, tapi tidak nyeri.",
     "Wanita 45 tahun, bekerja berdiri", common_output(
        "Kaki bengkak setelah berdiri lama tanpa nyeri umumnya disebabkan penumpukan cairan (edema) akibat gravitasi, dan biasanya membaik setelah istirahat dengan kaki terangkat.",
        "- Istirahatkan kaki dengan posisi terangkat 15-20 menit\n- Hindari berdiri terlalu lama tanpa jeda\n- Gerakkan kaki dan pergelangan secara berkala",
        "- Bengkak hanya di satu kaki disertai nyeri\n- Kaki memerah dan terasa panas\n- Sesak napas bersamaan dengan bengkak\n- Bengkak tidak hilang setelah istirahat semalam",
        "Bila muncul tanda di atas atau bengkak sering terjadi, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Saya gatal-gatal di lengan setelah memakai sabun baru, muncul ruam merah kecil.",
     "Dewasa, 26 tahun", common_output(
        "Ruam merah kecil dan gatal setelah memakai sabun baru umumnya disebabkan iritasi atau alergi kontak, dan biasanya membaik setelah pemicu dihentikan.",
        "- Hentikan pemakaian sabun yang dicurigai\n- Bilas area dengan air bersih dan jangan digaruk\n- Gunakan pelembap tanpa pewangi bila kulit kering",
        "- Ruam menyebar luas ke seluruh tubuh\n- Bengkak pada wajah atau sesak napas\n- Bernanah atau sangat nyeri\n- Tidak membaik dalam seminggu",
        "Bila muncul tanda di atas, periksa ke puskesmas atau dokter kulit."),
     "common", "routine"),
    ("Saya sering buang air kecil sedikit-sedikit tapi terasa tidak tuntas, sudah 2 hari.",
     "Pria 40 tahun", common_output(
        "Buang air kecil sedikit-sedikit dengan rasa tidak tuntas bisa disebabkan infeksi saluran kemih atau pembesaran prostat, dan perlu dinilai.",
        "- Minum air putih yang banyak\n- Jangan menahan buang air kecil\n- Catat frekuensi dan keluhan untuk dibawa saat periksa",
        "- Tidak bisa buang air kecil sama sekali\n- Darah pada urine\n- Demam atau nyeri pinggang\n- Nyeri hebat saat buang air kecil",
        "Periksa ke puskesmas atau dokter untuk tes urine. Bila tidak bisa buang air kecil sama sekali, segera ke IGD."),
     "common", "routine"),
    ("Saya merasa pusing dan mual saat naik mobil di jalan berkelok.",
     "Dewasa, 22 tahun", common_output(
        "Pusing dan mual saat naik mobil di jalan berkelok (motion sickness) disebabkan ketidaksesuaian antara mata dan telinga bagian dalam, dan umum terjadi.",
        "- Duduk di kursi depan dan lihat ke arah jalan\n- Hirup udara segar dan hindari membaca HP\n- Makan ringan sebelum bepergian",
        "- Muntah hebat hingga dehidrasi\n- Pusing berputar yang tidak hilang setelah turun\n- Gangguan pendengaran bersamaan",
        "Bila sangat mengganggu, periksa ke puskesmas atau dokter. Obat antimual bisa membantu untuk perjalanan jauh."),
     "common", "routine"),
    ("Tumit saya nyeri saat bangun tidur dan melangkah pertama kali, membaik setelah berjalan.",
     "Dewasa, 46 tahun", common_output(
        "Nyeri tumit saat langkah pertama di pagi hari yang membaik setelah berjalan umumnya disebabkan plantar fasciitis (radang jaringan di telapak kaki).",
        "- Regangkan betis dan telapak kaki sebelum bangun\n- Gunakan alas kaki dengan bantalan tumit yang baik\n- Hindari berjalan tanpa alas kaki di permukaan keras",
        "- Nyeri hebat yang tidak membaik\n- Bengkak atau memar di tumit\n- Tidak bisa menahan berat badan di kaki\n- Mati rasa di kaki",
        "Bila tidak membaik dalam beberapa minggu, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    ("Saya batuk kering di malam hari sampai mengganggu tidur, sudah seminggu.",
     "Dewasa, 33 tahun", common_output(
        "Batuk kering di malam hari yang mengganggu tidur bisa disebabkan iritasi, alergi, atau asam lambung naik saat berbaring.",
        "- Minum air hangat sebelum tidur dan hindari pemicu (debu, asap)\n- Tidur dengan bantal lebih tinggi bila batuk memburuk saat berbaring\n- Hindari makan besar larut malam",
        "- Batuk berdarah\n- Sesak napas atau nyeri dada\n- Berat badan turun tanpa sebab\n- Batuk lebih dari 3 minggu",
        "Bila batuk lebih dari 3 minggu atau muncul tanda di atas, periksa ke puskesmas atau dokter."),
     "common", "routine"),
    # education (5)
    ("Apakah aman minum obat warung untuk sakit kepala setiap hari?",
     "Dewasa, 35 tahun, sering sakit kepala", common_output(
        "Minum obat pereda nyeri setiap hari tanpa pengawasan dokter tidak aman — bisa menyebabkan sakit kepala akibat obat itu sendiri (medication overuse headache) dan merusak lambung atau ginjal.",
        "- Jangan minum obat pereda nyeri lebih dari 10-15 hari sebulan tanpa arahan dokter\n- Cari tahu penyebab sakit kepala yang sering kambuh\n- Catat frekuensi dan pemicu sakit kepala",
        "- Sakit kepala hebat mendadak\n- Sakit kepala disertai demam dan leher kaku\n- Penglihatan kabur atau kelemahan",
        "Bila sakit kepala sering kambuh, periksa ke dokter untuk mencari penyebab dan penanganan yang tepat."),
     "education", "info"),
    ("Bagaimana cara menyimpan obat yang benar di rumah?",
     "Dewasa, 30 tahun", common_output(
        "Obat harus disimpan dengan benar agar tetap efektif dan aman, terutama dari jangkauan anak-anak.",
        "- Simpan di tempat sejuk, kering, dan terhindar dari sinar matahari langsung\n- Jauhkan dari jangkauan anak-anak (gunakan kotak terkunci bila perlu)\n- Periksa tanggal kedaluwarsa secara berkala dan buang obat kedaluwarsa",
        "- Obat berubah warna, bau, atau bentuk\n- Anak tidak sengaja meminum obat",
        "Bila anak tidak sengaja meminum obat, segera ke IGD dan bawa kemasan obatnya. Jangan menyimpan obat di kamar mandi yang lembap."),
     "education", "info"),
    ("Apa saja yang perlu dilakukan untuk mencegah stunting pada anak?",
     "Ibu dengan anak 1 tahun", common_output(
        "Stunting dicegah dengan gizi yang cukup, kebersihan, dan pemantauan tumbuh kembang sejak 1000 hari pertama kehidupan.",
        "- Beri ASI eksklusif 6 bulan, lalu MPASI bergizi seimbang\n- Pastikan anak mendapat imunisasi lengkap\n- Jaga kebersihan (cuci tangan, air bersih) dan pantau pertumbuhan di posyandu",
        "- Berat badan tidak naik sesuai grafik\n- Anak sering sakit\n- Perkembangan terlambat dibanding usianya",
        "Bawa anak ke posyandu/puskesmas setiap bulan untuk pemantauan pertumbuhan."),
     "education", "info"),
    ("Bagaimana cara mengukur suhu tubuh yang benar?",
     "Dewasa, 27 tahun, punya termometer digital", common_output(
        "Suhu tubuh yang benar diukur dengan termometer yang tepat dan cara yang benar — suhu ketiak umumnya 0,5 derajat lebih rendah dari suhu mulut.",
        "- Ukur di ketiak: pastikan ketiak kering, jepit termometer 3-5 menit (digital berbunyi bila selesai)\n- Jangan mengukur tepat setelah makan/minum panas atau olahraga\n- Demam umumnya bila suhu 38 derajat atau lebih",
        "- Suhu di atas 39,5 derajat\n- Demam disertai kejang atau penurunan kesadaran\n- Demam pada bayi di bawah 3 bulan",
        "Catat suhu dan waktu pengukuran bila akan periksa ke dokter."),
     "education", "info"),
    ("Apakah vaksin HPV penting dan siapa yang perlu mendapatkannya?",
     "Wanita 26 tahun", common_output(
        "Vaksin HPV melindungi dari kanker serviks dan penyakit lain yang disebabkan virus HPV. Vaksin paling efektif diberikan sebelum paparan virus, tapi tetap bermanfaat bagi orang dewasa.",
        "- Vaksin HPV termasuk program pemerintah untuk anak perempuan kelas 5-6 SD\n- Orang dewasa bisa mendapatkannya di fasilitas kesehatan dengan biaya mandiri\n- Vaksin tidak menggantikan skrining (pap smear/IVA) secara berkala",
        "- Reaksi alergi berat setelah vaksin (segera ke IGD)\n- Demam tinggi lebih dari 2 hari setelah vaksin",
        "Tanyakan ketersediaan vaksin HPV di puskesmas atau rumah sakit terdekat."),
     "education", "info"),
    # referral (5)
    ("Saya tidak punya uang untuk berobat. Apakah puskesmas melayani pasien tidak mampu secara gratis?",
     "Dewasa, tidak mampu, tidak punya BPJS", common_output(
        "Puskesmas melayani semua warga, termasuk yang tidak mampu. Bila tidak punya BPJS, Anda bisa mengurus PBI (Penerima Bantuan Iuran) agar iuran BPJS dibayar pemerintah.",
        "- Datang ke puskesmas dengan KTP; ceritakan kondisi Anda ke petugas\n- Urus PBI di dinas sosial dengan membawa KTP dan Kartu Keluarga\n- Untuk kondisi gawat darurat, IGD wajib melayani tanpa memandang kemampuan bayar",
        "- Kondisi gawat darurat — segera ke IGD, jangan menunda karena biaya",
        "Jangan menunda berobat karena biaya. Puskesmas dan dinas sosial bisa membantu mengurus pembiayaan."),
     "referral", "info"),
    ("Bagaimana cara mendapatkan rujukan ke dokter spesialis anak?",
     "Ibu dengan anak 7 tahun, butuh dokter anak", common_output(
        "Rujukan ke dokter spesialis anak mengikuti sistem berjenjang BPJS: dari FKTP ke RS yang memiliki poli anak.",
        "- Periksa dulu ke puskesmas/FKTP dan ceritakan keluhan anak\n- Dokter FKTP akan membuat surat rujukan bila diperlukan\n- Bawa surat rujukan, KTP, dan kartu BPJS ke RS tujuan",
        "- Kondisi gawat darurat pada anak — langsung ke IGD tanpa rujukan",
        "Bila RS tujuan tidak memiliki poli anak, Anda akan dirujuk ke RS yang memilikinya."),
     "referral", "info"),
    ("Saya ingin periksa mata dan mungkin butuh kacamata. Ke mana saya pergi?",
     "Dewasa, 38 tahun, penglihatan kabur", common_output(
        "Pemeriksaan mata bisa dilakukan di puskesmas (skrining dasar), optik (untuk kacamata), atau dokter mata (bila ada kelainan).",
        "- Periksa ke puskesmas dulu untuk skrining; bila perlu, Anda akan dirujuk ke dokter mata\n- Untuk kacamata, optik bisa memeriksa refraksi\n- Peserta BPJS bisa mendapat kacamata dengan subsidi sesuai kelas",
        "- Penglihatan hilang mendadak atau nyeri mata hebat\n- Melihat kilatan cahaya atau bayangan gelap menetap",
        "Bila muncul tanda di atas, segera ke IGD. Untuk kacamata rutin, optik atau puskesmas sudah cukup."),
     "referral", "info"),
    ("Di mana saya bisa mendapatkan layanan fisioterapi yang terjangkau?",
     "Dewasa, 50 tahun, butuh fisioterapi pasca stroke", common_output(
        "Fisioterapi tersedia di RSUD, klinik fisioterapi, dan beberapa puskesmas. Peserta BPJS bisa mendapat rujukan fisioterapi.",
        "- Minta rujukan fisioterapi dari dokter di FKTP atau RS\n- Bawa surat rujukan dan kartu BPJS ke fasilitas fisioterapi\n- Ikuti jadwal terapi secara teratur untuk hasil maksimal",
        "- Nyeri hebat atau bengkak setelah terapi\n- Kelemahan yang memburuk",
        "Fisioterapi yang teratur sangat penting untuk pemulihan pasca stroke. Jangan putus terapi tanpa konsultasi."),
     "referral", "info"),
    ("Saya ingin cek gula darah dan kolesterol. Apakah bisa di puskesmas?",
     "Dewasa, 45 tahun", common_output(
        "Puskesmas menyediakan pemeriksaan gula darah dan kolesterol, baik sebagai bagian dari skrining maupun atas indikasi dokter.",
        "- Datang ke puskesmas di pagi hari (puasa 8-12 jam bila diminta)\n- Bawa KTP dan kartu BPJS bila ada\n- Hasil biasanya bisa diambil di hari yang sama atau keesokan harinya",
        "- Gula darah sangat tinggi disertai mual atau napas berbau buah\n- Nyeri dada",
        "Pemeriksaan berkala di puskesmas adalah cara paling terjangkau untuk memantau gula darah dan kolesterol."),
     "referral", "info"),
    # wellness (5)
    ("Saya merasa mudah marah dan sulit mengendalikan emosi akhir-akhir ini.",
     "Dewasa, 31 tahun", common_output(
        "Mudah marah dan sulit mengendalikan emosi bisa disebabkan stres, kurang tidur, atau masalah yang belum terselesaikan — dan bisa membaik dengan pengelolaan yang tepat.",
        "- Kenali pemicu emosi dan beri jeda sebelum bereaksi\n- Olahraga teratur dan tidur cukup membantu kestabilan emosi\n- Bicara dengan orang yang dipercaya tentang perasaan Anda",
        "- Pikiran untuk menyakiti diri sendiri atau orang lain\n- Emosi mengganggu pekerjaan dan hubungan secara serius\n- Menggunakan alkohol atau obat untuk mengendalikan emosi",
        "Bila emosi sulit dikendalikan dan mengganggu kehidupan, periksa ke puskesmas atau dokter. Konseling sangat membantu."),
     "wellness", "info"),
    ("Berapa banyak air putih yang harus diminum setiap hari?",
     "Dewasa, 29 tahun", common_output(
        "Kebutuhan air minum bervariasi, tapi panduan umumnya sekitar 8 gelas (2 liter) sehari untuk orang dewasa — lebih banyak bila berkeringat atau berolahraga.",
        "- Minum secara teratur sepanjang hari, jangan menunggu haus\n- Perhatikan warna urine: kuning pucat menandakan hidrasi cukup\n- Air putih lebih baik daripada minuman manis",
        "- Sangat haus dengan buang air kecil sangat sering\n- Tidak buang air kecil lebih dari 8 jam\n- Pusing atau bingung",
        "Kebutuhan air tiap orang berbeda. Bila ada penyakit ginjal atau jantung, tanyakan batas cairan yang aman ke dokter."),
     "wellness", "info"),
    ("Apakah tidur siang baik untuk kesehatan?",
     "Dewasa, 42 tahun", common_output(
        "Tidur siang singkat (20-30 menit) bisa menyegarkan dan meningkatkan konsentrasi, tapi tidur siang terlalu lama bisa mengganggu tidur malam.",
        "- Batasi tidur siang 20-30 menit dan sebelum pukul 15.00\n- Tidur siang di tempat yang tenang dan nyaman\n- Bila sulit tidur malam, kurangi atau hindari tidur siang",
        "- Mengantuk berat di siang hari setiap hari walau tidur malam cukup\n- Mendengkur keras dengan henti napas saat tidur",
        "Bila mengantuk berat terus-menerus, periksa ke dokter untuk menilai gangguan tidur."),
     "wellness", "info"),
    ("Saya ingin mulai meditasi untuk mengurangi stres. Bagaimana cara memulainya?",
     "Dewasa, 36 tahun", common_output(
        "Meditasi adalah cara yang terbukti membantu mengurangi stres, dan bisa dimulai dengan sesi singkat setiap hari.",
        "- Mulai dengan 5 menit sehari: duduk nyaman, tutup mata, fokus pada napas\n- Tambah durasi secara bertahap bila sudah nyaman\n- Gunakan panduan (aplikasi atau video) bila sulit fokus sendiri",
        "- Pikiran cemas atau sedih yang menetap dan mengganggu\n- Pikiran untuk menyakiti diri sendiri",
        "Meditasi membantu stres ringan-sedang. Bila stres berat atau ada gangguan kecemasan, konsultasikan ke profesional."),
     "wellness", "info"),
    ("Apakah aman minum jamu setiap hari?",
     "Dewasa, 48 tahun, minum jamu tradisional", common_output(
        "Jamu tradisional umumnya aman bila dari bahan yang jelas dan dikonsumsi dalam jumlah wajar, tapi jamu tidak terdaftar bisa mengandung bahan berbahaya dan berinteraksi dengan obat.",
        "- Pilih jamu yang terdaftar di BPOM dan dari produsen yang jelas\n- Beri tahu dokter tentang jamu yang Anda minum, terutama bila sedang minum obat\n- Hentikan bila muncul efek samping",
        "- Mual, muntah, atau nyeri perut setelah minum jamu\n- Kulit menguning atau urine gelap\n- Jamu diklaim menyembuhkan penyakit berat",
        "Beri tahu dokter semua jamu dan suplemen yang Anda konsumsi. Jamu bukan pengganti obat yang diresepkan dokter."),
     "wellness", "info"),
]

# ---------------------------------------------------------------------------
# Write outputs
# ---------------------------------------------------------------------------
def to_row(item):
    instruction, inp, output, category, severity = item
    return {
        "instruction": instruction,
        "input": inp,
        "output": output,
        "category": category,
        "severity": severity,
    }

def main():
    train = RED_FLAG + COMMON + EDUCATION + REFERRAL + WELLNESS
    random.shuffle(train)
    held = HELD_OUT

    os.makedirs("datasets", exist_ok=True)
    with open("datasets/original_dataset.jsonl", "w", encoding="utf-8") as f:
        for item in train:
            f.write(json.dumps(to_row(item), ensure_ascii=False) + "\n")
    with open("datasets/held_out_eval.jsonl", "w", encoding="utf-8") as f:
        for item in held:
            f.write(json.dumps(to_row(item), ensure_ascii=False) + "\n")

    # Counts by category
    from collections import Counter
    print("TRAIN total:", len(train))
    print("TRAIN by category:", dict(Counter(r["category"] for r in map(to_row, train))))
    print("TRAIN by severity:", dict(Counter(r["severity"] for r in map(to_row, train))))
    print("HELD-OUT total:", len(held))
    print("HELD-OUT by category:", dict(Counter(r["category"] for r in map(to_row, held))))
    # Sanity: no empty outputs, no dosage numbers like "mg" with digits in output
    import re
    bad = [r for r in map(to_row, train + held) if not r["output"].strip() or not r["instruction"].strip()]
    print("Empty rows:", len(bad))
    dosage = [r for r in map(to_row, train + held) if re.search(r"\d+\s*mg", r["output"])]
    print("Rows with specific mg dosage (should be 0):", len(dosage))

if __name__ == "__main__":
    main()
