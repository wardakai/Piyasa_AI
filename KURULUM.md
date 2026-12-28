# Bağımsız AI Piyasa Yorumlayıcı

Bu paket mevcut `wardakai/Piyasa_botu` deponuza **hiç dokunmaz**. Onun yayınladığı
`https://wardakai.github.io/Piyasa_botu/data.json` dosyasını dışarıdan okur ve
**Gemini API** ile her 3 saatte bir ayrı bir Türkçe değerlendirme raporu üretir.

## Kurulum
1. GitHub'da ayrı yeni bir depo açın (ör. `Piyasa_AI`).
2. Bu ZIP içindeki dosyaları o depoya yükleyin.
3. `aistudio.google.com` üzerinden ücretsiz bir **Gemini API Key** alın.
4. Yeni deponuzda **Settings → Secrets and variables → Actions → New repository secret**:
   - **Name:** `GEMINI_API_KEY` | **Secret:** aldığınız anahtar
   - İsterseniz ayrıca `NTFY_TOPIC` (ayrı bir konu adı veya aynısı) ekleyebilirsiniz.
5. **Actions → AI Piyasa Yorumlayici → Run workflow** ile ilk raporu çalıştırın.
6. Arayüz için **Settings → Pages → Branch: `main` / `/docs` → Save** yapın.
