# Üçüncü taraf bileşenler ve lisanslar

Bu repo, yerel arayüz (bist-ui, `ui/` ve derlenmiş `src/bist/ui/static/`) için aşağıdaki üçüncü
taraf yazılımları içerir veya kullanır. Derlenmiş paket (`static/`) bunların derlenmiş kopyalarını
içerir; lisans metinleri ilgili paketlerde (`ui/node_modules/<paket>/LICENSE`) ve aşağıdaki
kaynaklarda bulunur.

| Bileşen | Kullanım | Lisans | Telif / kaynak |
|---|---|---|---|
| Beautiful UI | Arayüz bileşenleri ve tasarım belirteçleri (`ui/src/vendor/beautiful-ui/`, kopyalanmış ve uyarlanmış) | MIT | Copyright (c) 2026 Shane Levine — https://github.com/slev12397/beautiful-ui (tam metin `ui/src/vendor/beautiful-ui/LICENSE`) |
| React, React DOM | Arayüz çalışma zamanı | MIT | Meta Platforms, Inc. |
| Tailwind CSS, @tailwindcss/vite | Stil derleme | MIT | Tailwind Labs, Inc. |
| Vite, @vitejs/plugin-react | Derleme (yalnız geliştirme) | MIT | VoidZero Inc. ve katkıda bulunanlar |
| TypeScript | Tip denetimi (yalnız geliştirme) | Apache-2.0 | Microsoft Corp. |
| liveline | InsightCards grafikleri | MIT | benjitaylor — https://github.com/benjitaylor/liveline |
| glimm | PromptBar efekti | MIT | nomanjack — https://github.com/nomanjack/glimm |
| iconoir-react | İkonlar (SidebarNav'daki ücretli ikon paketi yerine) | MIT | Luca Burgio ve katkıda bulunanlar — https://github.com/iconoir-icons/iconoir |
| shadow-plugin | Tailwind gölge yardımcıları (Beautiful UI temeli) | MIT | npm: shadow-plugin |
| class-variance-authority, clsx, tailwind-merge | Sınıf yardımcıları (Beautiful UI atoms) | MIT | Joe Bell; Luke Edwards; Dany Castillo |
| Inter (@fontsource/inter) | Arayüz fontu (yerel dosya) | OFL-1.1 | Rasmus Andersson — https://rsms.me/inter |
| JetBrains Mono (@fontsource/jetbrains-mono) | Eş aralıklı font (yerel dosya) | OFL-1.1 | JetBrains s.r.o. |
| FastAPI, Starlette, Uvicorn, httpx | Arayüz sunucusu (`[ui]` ekstrası) | MIT / BSD-3-Clause | Sebastián Ramírez; Encode OSS Ltd. |

Beautiful UI'nin `@central-icons-react` (ücretli) bağımlılığı kullanılmaz.
