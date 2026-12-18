# TBDY 2018 & TS 500 Betonarme Çizim Uygulaması

TBDY 2018 ve TS 500 yönetmeliklerine uygun betonarme yapı elemanlarının (**Kiriş, Kolon, Döşeme / Düşük Döşeme, Perde, Merdiven**) boykesit, enkesit, plan ve ölçülendirme çizimlerini üreten; mobil uyumlu canlı vektörel SVG önizleme, A4 yatay vektörel PDF pafta ve AutoCAD uyumlu DXF (sistemde ODA File Converter varsa otomatik DWG) çıktısı veren mühendislik uygulaması.

## 1. Bilgisayarda Tek Tıkla Çalıştırma

Klasördeki **`baslat.bat`** dosyasına çift tıklamanız yeterlidir:
- İlk çalıştırmada `.venv` ortamını ve `requirements.txt` bağımlılıklarını otomatik kurar.
- Tarayıcıda `http://127.0.0.1:8000` adresini otomatik açar.
- Aynı Wi-Fi ağındaki telefonunuzdan da terminalde yazan `http://<BILGISAYAR-IP>:8000` adresine girip kullanabilirsiniz.

## 2. Her Yerden 7/24 Telefon ve Bilgisayar Erişimi (Bulut / Docker)

Proje doğrudan buluta yayınlanmaya hazırdır (`Dockerfile` + `render.yaml` + Linux Türkçe PDF fontu `fonts-dejavu-core` dahildir):

### Render.com (Ücretsiz / En Kolay)
1. Bu klasörü bir GitHub deposuna yükleyin.
2. [render.com](https://render.com) → **New → Blueprint** seçip deponuzu bağlayın (`render.yaml` otomatik algılanır).
3. Yayın tamamlandığında verilen `https://....onrender.com` bağlantısını hem telefonunuzdan (4G/5G dahil) hem bilgisayarınızdan açabilirsiniz. Telefonda tarayıcı menüsünden **"Ana Ekrana Ekle"** diyerek uygulama simgesi gibi kullanabilirsiniz.

### Docker ile Kendi Sunucunuzda
```bash
docker build -t tbdy2018-cad .
docker run -d -p 8000:8000 --name tbdy2018-cad tbdy2018-cad
```

## 3. Otomatik DWG Çıktısı (ODA File Converter)

Sisteminizde **ODA File Converter** kuruluysa yürütülebilir dosya otomatik algılanır (`PATH`, `C:\Program Files\ODA\...` veya `ODA_CONVERTER_PATH`) ve **DWG İndir** düğmesi etkinleşir.

## 4. Testler

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
