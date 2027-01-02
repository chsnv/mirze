# Dəyişikliklər

Hər versiya 90 səhv cümlə ilə yoxlanır. "İlk cavab" o deməkdir ki, cümlələr qaydalar dondurulandan sonra verilib, Mirzə onları əvvəl görməyib. Turdan sonra tapılan səhvlər düzəldilir, ona görə köhnə turların indiki nəticəsi daha yüksəkdir və sübut sayılmır.

## Hazırlanır (hələ buraxılmayıb): zəif modulların möhkəmləndirilməsi

Yeni mövzu yoxdur: birinci kitabın 115 mövzusunun hamısı 0.8-də öyrədilmişdi. Bu işdə Mirzənin səhv etdiyi yerlər təkrar öyrədilir.

**Yekun imtahan (eyni 945 səhv cümlə): 805 → 861. 315 düzgün cümlədən 314-ü olduğu kimi qalır.** Hədəf 935-dir (hər modulda 90-dan 89). Ona hələ yalnız 7-ci modul çatıb.

| Model | 945-dən düz |
|---|---|
| 0.8 | 805 |
| 11-ci | 833 |
| 12-ci | 835 |
| 13-cü (birləşmiş) | 838 |
| 14-cü (`ders-16`) | 849, indiki qaydalarla 850 |
| 15-ci (`ders-17`) | 854 |
| 16-cı (`ders-18`) | 855 |
| 17-ci (`ders-19`) | 856, indiki qaydalarla 861 |
| 18-ci (`ders-20`) | **861** |

| Modul (45 səhv cümlədən düz) | 0.8 | İndi | Fərq |
|---|---|---|---|
| 1. İndiki zaman | 41 | 43 | +2 |
| 2. Keçmiş zaman | 41 | 42 | +1 |
| 3. Present perfect | 41 | 41 | 0 |
| 4. Passiv | 37 | 40 | +3 |
| 5. Fel formaları: am, do, have | 39 | 42 | +3 |
| 6. Gələcək zaman | 42 | 42 | 0 |
| 7. can, must, should | 45 | 45 | 0 |
| 8. there və it | 40 | 42 | +2 |
| 9. Köməkçi fellər, isn't it? | 32 | 40 | +8 |
| 10. Suallar | 35 | 41 | +6 |
| 11. Başqasının sözü | 36 | 39 | +3 |
| 12. -ing və to | 36 | 42 | +6 |
| 13. go, get, do, make, have | 35 | 41 | +6 |
| 14. Əvəzliklər, yiyəlik | 34 | 41 | +7 |
| 15. a və the | 37 | 40 | +3 |
| 16. some, any, one, every | 39 | 40 | +1 |
| 17. Sifət və zərf | 40 | 40 | 0 |
| 18. Söz sırası | 36 | 39 | +3 |
| 19. if, who, because | 42 | 42 | 0 |
| 20. Ön sözlər | 38 | 39 | +1 |
| 21. turn on, get up kimi fellər | 39 | 40 | +1 |

| Başqa testlər | 0.8 | İndi |
|---|---|---|
| Köhnə modul imtahanları (3420) | 3261 | 3342 |
| Onların düzgün cümlələri (1140) | 1133 | 1133 |
| Çaşdırıcı testlər (hərəsi 90) | 89 və 82 | 90 və 89 |
| Adlar və hərflər (18) | 16 | 18 |
| Tatoeba-dan 10 000 düzgün cümlədən toxunduğu | 95 | 105 |

Əlavə olunanlar:

- Dərs qəlibləri 980-dən 5 513-ə çatdı. 4 955-i 17-ci modeldə öyrədilib. Son 558-i yekun imtahandakı səhvlərə görə yazılıb və hələ öyrədilməyib.
- Yekun imtahanın səhvlərinə 2027-01-02-də baxılıb. Bundan sonrakı ballar təmiz ölçü deyil, yeni imtahan lazımdır.
- Dərslər indi uzun, gündəlik cümlələrdir. Mirzə qısa cümlədə bildiyi qaydanı uzun cümlədə tez-tez itirirdi.
- `lessons/duz.txt`: 293 düzgün cümlə qəlibi. Mirzə düz cümləyə toxunmamağı öyrənir ("The new shop opened last week"). Son 129-u hələ öyrədilməyib.
- Yeni düzəlişlər: "She tells us always stories" → "She always tells us stories", "its going to" → "it's going to", "have a good travel" → "have a good trip", "he felt off his bike" → "he fell off his bike", "The baby has three months" → "The baby is three months old", "he said me goodbye" → "he said goodbye to me".
- Yeni mövzular üçün dərslər: "fewer / less", "neither ... nor", "such a nice day", "prefer tea to coffee", "I wish I had", "Let's go, shall we?", "turn the music down". 17-ci modeldə öyrədilib.
- "washing it self" → "washing itself", "plaied" → "played", "Which do you prefer colour" → "Which colour do you prefer", "Why you not are" → "Why aren't you". Tanımadığı ada artıq "a" qoymur ("A Tural won't come").
- "I have a dog. Dog is small" → "The dog is small" (əvvəl "The Dog" yazırdı), "two sister-in-laws" → "two sisters-in-law".
- "I work in a bank. Do you?" kimi sual artıq səhv sayılmır.
- Boş cümlə veriləndə proqram çökmür.
- VNNI əmrləri olmayan prosessorlarda model susurdu, heç bir səhv tapmırdı. Düzəldildi.
- Bəzi düzəlişlərə yanlış qayda izahı çıxırdı (put, say/tell, söz sırası), düzəldildi. Yeni izahlar hələ qaralamadır.
- Öyrətmə növbəsi özü işləyir (`.github/workflows/next.yml`): dərs bitəndə yeni model əvvəlki ilə eyni imtahanı verir, sonra növbəti dərs başlayır. Model geri qalsa, növbəti dərs əvvəlki modeldən davam edir.

Hələ zəif olan: uzun cümlələr, phrasal verb-lər, söz sırası, "so do I". "You mustn't" → "You don't have to" düzəlişini model hələ edə bilmir.

## 0.8 (2027-01-01): birinci kitabın bütün mövzuları, 21 modul

**Yekun imtahan, ilk cavab: 945 səhv cümlədən 805 (90-dan 77), 315 düzgün cümlədən 314-ü olduğu kimi qaldı.** İmtahan (`tests/s01.tsv` – `s21.tsv`) öyrətmədən əvvəl yazılıb, model onu görməyib, səhvlərinə də baxılmayıb: yalnız ballar hesablanıb.

**Hədəf hər modulda 90-dan 89 idi. Ona yalnız 7-ci modul çatıb.** Ən zəif modullar: 9, 14, 10 və 13.

| Modul | Təzə sual: 45 səhvdən düz | | 15 düz cümlədən toxunulmayan | Köhnə suallar: 90-dan orta |
|---|---|---|---|---|
| 1. İndiki zaman | 41 | 91 % | 15 | 88 |
| 2. Keçmiş zaman | 41 | 91 % | 15 | 87 |
| 3. Present perfect | 41 | 91 % | 15 | 87 |
| 4. Passiv | 37 | 82 % | 15 | 84 |
| 5. Fel formaları: am, do, have | 39 | 87 % | 15 | 84 |
| 6. Gələcək zaman | 42 | 93 % | 15 | 85 |
| 7. can, must, should | 45 | 100 % | 15 | 88 |
| 8. there və it | 40 | 89 % | 15 | 87 |
| 9. Köməkçi fellər, isn't it? | 32 | 71 % | 14 | 86 |
| 10. Suallar | 35 | 78 % | 15 | 88 |
| 11. Başqasının sözü | 36 | 80 % | 15 | 83 |
| 12. -ing və to | 36 | 80 % | 15 | 87 |
| 13. go, get, do, make, have | 35 | 78 % | 15 | 85 |
| 14. Əvəzliklər, yiyəlik | 34 | 76 % | 15 | 80 |
| 15. a və the | 37 | 82 % | 15 | 82 |
| 16. some, any, one, every | 39 | 87 % | 15 | 86 |
| 17. Sifət və zərf | 40 | 89 % | 15 | 87 |
| 18. Söz sırası | 36 | 80 % | 15 | 80 |
| 19. if, who, because | 42 | 93 % | 15 | 82 |
| 20. Ön sözlər | 38 | 84 % | 15 | 89 |
| 21. turn on, get up kimi fellər | 39 | 87 % | 15 | 82 |

"Köhnə suallar" o imtahanlardır ki, onların səhvlərinə baxılıb və oxşarları öyrədilib. Ona görə həmin sütun yüksəkdir və sübut sayılmır.

| Başqa testlər | Nəticə |
|---|---|
| Köhnə modul imtahanlarının cəmi | 3420-dən 3261 |
| Onların düzgün cümlələri | 1140-dan 1133 |
| Ümumi imtahan (`tests/sentences.tsv`) | 90-dan 85, 60 düzgün cümlənin heç birinə toxunmadı |
| Çaşdırıcı testlər (`tricky`, `tricky2`) | 90-dan 89 və 82 |
| Adlar və hərflər | 18-dən 16, 14-dən 14 |
| Tatoeba-dan 10 000 düzgün cümlə | 95-nə toxunur (bir hissəsi doğrudan səhvdir) |
| Ölçü | model 14 MB, dil duyumu ilə 38 MB |
| Sürət, yaddaş | bir cümlə təxminən 5,5 ms, təxminən 115 MB (i5-12450H, bir nüvə) |

Modelin gücü necə artıb (eyni 3420 köhnə sual): 7-ci öyrətmə 3084, 8-ci 3175, 9-cu 3261.

- 2–21-ci modullar öyrədildi: keçmiş zamandan phrasal verb-lərə qədər. Hər mövzu üçün ayrıca səhv düzəldən fayl (`mirze/noise_*.py`) və 980-dən çox cümlə şablonu (`lessons/sablon.txt`) var.
- Öyrətmə 16 maşında yan-yana gedir (`.github/workflows/train-parallel.yml`): iki saatdan az.
- Model düz tapdığını köhnə qoruyucu qaydalar bəzən silirdi ("Let's don't", "So I do"). Qaydalar yumşaldıldı.
- Hər düzəliş növünün öz əminlik həddi var (`mirze/sure.py`). Düzgün cümlələrə boş yerə toxunma 10 000-dən 168-dən 95-ə endi. Əvəzində yekun imtahanda 945-dən 818 əvəzinə 805 düzəlir. 0.5-dən sonrakı modellər bu baxımdan pisləşmişdi: köhnə model eyni cümlələrdə 88-nə toxunur.
- "She is is older" kimi təkrar söz yazmır.
- Ölçü dəyişib: qısa və uzun forma eyni cavab sayılır ("isn't" = "is not", "I'm" = "I am").
- Qaydaların azərbaycanca izahları hələ qaralamadır.

## 0.7 (2026-12-31): adlar və hərflər

**Ad və hərf testi (`tests/names.tsv`): 18 səhv cümlədən 17, 14 düzgün cümlədən 13.** 0.6 bu testdə 0 və 0 edir, çünki test məhz bu səhvləri yoxlamaq üçün yazılıb. Çaşdırıcı testlər və köhnə turlar dəyişmədi.

- Azərbaycan hərfləri itmir: əvvəl "Gəncə" → "G nc", "Şəki" → "a ki" olurdu.
- "He's got a new phone" düzgün qalır: əvvəl "He is got" olurdu.
- "well-known" və dırnaqlar olduğu kimi qalır.
- Səhv yoxdursa, cümlə yazıldığı kimi qaytarılır.
- Ölçü sərtləşdi: düzgün cümlə hərfi-hərfinə eyni qalmalıdır. Köhnə ölçü "he is got" kimi pozulmaları görmürdü. 0.5-in birinci çaşdırıcı testdəki nəticəsi buna görə 39 yox, 38-dir (40-dan).

## 0.6 (2026-12-31): çaşdırıcı suallar

**İkinci çaşdırıcı test, ilk cavab: 90-dan 71.** Eyni suallarda 0.5 versiyası 45 edir. 40 düzgün cümlənin heç birinə toxunmadı.

| Növ | 0.5 | 0.6 |
|---|---|---|
| Mübtəda feldən uzaqdır | 8/9 | 8/9 |
| Aldadıcı isimlər | 9/9 | 9/9 |
| Qısa cavab | 0/9 | 6/9 |
| who / what sualları | 5/9 | 8/9 |
| Zamanı o biri cümlə göstərir | 2/9 | 5/9 |
| Fikir felləri | 7/9 | 7/9 |
| have / have got | 6/9 | 9/9 |
| Bir cümlədə çox səhv | 3/9 | 4/9 |
| Söz sırası | 4/9 | 8/9 |
| Oxşar formalar | 1/9 | 7/9 |

- Yeni fayl `mirze/tricky.py`: söz sırası, its / it's, your / you're, "who does live", "don't have got", qısa cavab.
- Zamanı əvvəlki cümlədən də tapır: "Where's Murad? He sleeps." → "He is sleeping."
- İnkarı silmir: əvvəl "don't belong" bəzən "does belong" olurdu.
- Dörd yeni qayda izahı (`rules/az.yaml`), qaralamadır.

## 0.5 (2026-12-31): qarışıq model

**11-ci tur, ilk cavab: 90-dan 83.** Eyni suallarda ilk model 78, 8-ci mövzu modeli 84 edib. Qarışıq 8-ci mövzu modeli qədər düzəldir, amma düzgün cümlələrə daha az toxunur.

- Çaşdırıcı test əlavə edildi (`tests/tricky.tsv`). **İlk cavab: 90-dan 40**, 40 düzgün cümlədən 38-i olduğu kimi qaldı (əvvəl burada 39 yazılmışdı, 0.7-yə bax).
- İki modelin çəkiləri birləşdirildi (`mirze/mix.py`): 25% ümumi model, 75% 8-ci mövzu modeli. Ölçü və sürət dəyişmədi.
- Düzgün cümlələrə boş yerə toxunma: 2500-dən təxminən 17 (8-ci mövzu modelində 24).
- "went to home" → "went home", "going to shopping" → "going shopping", "went to cinema" → "went to the cinema".
- "Why do you cry? What's wrong?" → "Why are you crying?": ikinci cümləyə də baxır.
- "She works in a bank now" və "What is Murad cooking?" kimi düzgün cümlələrə toxunmur.
- Qısa yazı səhvləri: bu → but, wich → which, scool → school.

## 0.4 (2026-12-31): 8-ci mövzu modeli

**10-cu tur, ilk cavab: 90-dan 84.** Eyni suallarda ilk model 82, ikinci model 83 edib.

- "I am doing, yoxsa I do" üçün nümunələr təxminən 0,1%-dən 5%-ə qaldırıldı. Bu mövzu: 20-dən 18 (ilk modeldə 15).
- Sabit qaydalar olmadan modelin özü: 90-dan 79 (ilk modeldə 48).

## 0.3 (2026-12-31): sabit qaydalar

| Tur | İlk cavab |
|---|---|
| 1 | 45-dən 35 |
| 2 | 90-dan 71 |
| 3 | 90-dan 78 |
| 4 | 90-dan 82 |
| 5 | 90-dan 76 |
| 6 | 90-dan 86 |
| 7 | 90-dan 80 |
| 8 | 90-dan 84 |
| 9 | 90-dan 83 |

- Dəyişməyən qrammatika qaydaları kodla yazıldı (`mirze/grammar.py`).
- Zamanı vaxt sözündən və mövzudan seçir, bilinməyəndə iki cavab verir.
- "I isn't raining" → "It isn't raining": sözün hava, yoxsa insan haqqında olduğunu nəzərə alır.
- Yazı səhvləri: siting → sitting, studyes → studies, cofee → coffee.

## 0.2 (2026-12-31): A1, 1-ci modul

- A1-in 1-ci modulunun 9 mövzusu üçün səhv növləri və imtahan.
- `mirze.play`: terminalda özün sına və qiymət ver.

## 0.1 (2026-12-30): ilk versiya

**Ümumi imtahan: 90-dan 67.**

- Hər sözə etiket verən kiçik model, 14 MB.
