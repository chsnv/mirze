# Dəyişikliklər

Hər versiya 90 səhv cümlə ilə yoxlanır. "İlk cavab" o deməkdir ki, cümlələr qaydalar dondurulandan sonra verilib, Mirzə onları əvvəl görməyib. Turdan sonra tapılan səhvlər düzəldilir, ona görə köhnə turların indiki nəticəsi daha yüksəkdir və sübut sayılmır.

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
