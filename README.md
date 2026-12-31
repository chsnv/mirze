# Mirzə

Azərbaycanlılar üçün kiçik ingilis dili müəllimi. Cümlədəki səhvi tapır, düzgününü verir, qaydanı azərbaycanca deyir.

```
Sən:      She is more taller from me.
Düzgünü:  She is taller than me.
  more → (artıqdır): -er ilə düzələn sifətin qarşısına more, -est ilə düzələnin qarşısına most yazılmır.
  from → than: Müqayisədə "-dan, -dən" ingiliscə from yox, than olur.
```

Söhbət edən böyük model deyil. Hər sözə bir etiket verir ("keçmiş zaman lazımdır", "artıqdır", "qarşısına to yaz"), qalanını adi kod edir. Ona görə kiçikdir və adi prosessorda işləyir.

## Vəziyyəti

Sınaqdadır. İndi A1-in 1-ci modulunu bilir: indiki zaman, 9 mövzu (am / is / are, I am doing, I do, have got).

**Təzə 90 səhv cümlədən 83-nü ilk cavabda düz edir.** Bu cümlələr əllə yazılıb, model də, qaydalar da onları əvvəl görməyib (11-ci tur).

| | Nəticə |
|---|---|
| 1-ci modul, 11-ci tur | 90-dan 83 |
| Onlardan ən çətin mövzu: I am doing, yoxsa I do | 20-dən 15 |
| Çaşdırıcı test, ilk cavab (`tests/tricky2.tsv`) | 90-dan 71 |
| Azərbaycan adları və hərfləri (`tests/names.tsv`) | 18-dən 17 |
| Ümumi imtahan, bütün səviyyələr (`tests/sentences.tsv`) | 90-dan 75 |
| Düzgün cümlələrə boş yerə toxunur | 2500-dən təxminən 17-nə |
| Ölçü | 14 MB |
| Sürət | bir cümlə təxminən 5 ms (i5-12450H, bir nüvə) |
| Yaddaş | bütün proqram təxminən 340 MB |

Hər versiyanın nəticəsi: [CHANGELOG.md](CHANGELOG.md).

Bilinən problemlər:

- Keçmiş zaman və ondan sonrakı mövzular hələ modul kimi öyrədilməyib, A2-dən yuxarı zəifdir.
- "I am doing, yoxsa I do" sualında vaxt sözü olmayanda bəzən səhv edir.
- Sıxılmış model bəzi prosessorlarda səhvləri görmür. GitHub-ın serverində belə olub.
- Qaydaların izahları (`rules/az.yaml`) qaralamadır.

## Necə qurulub

| Fayl | İşi |
|---|---|
| `mirze/noise.py` | Düzgün cümləni azərbaycanlının etdiyi səhvə çevirir: "two brother", "taller from me", "I am agree" |
| `mirze/build_data.py` | Tatoeba cümlələrindən öyrətmə məlumatı və söz formaları cədvəli |
| `mirze/train.py`, `mirze/export.py` | Öyrədir, 8 bitə sıxır |
| `mirze/mix.py` | İki öyrədilmiş modelin çəkilərini bir modeldə birləşdirir |
| `mirze/grammar.py` | Dəyişməyən qrammatika qaydaları, kodla |
| `mirze/tricky.py` | Çaşdırıcı hallar: söz sırası, its / it's, qısa cavab, əvvəlki cümlə |
| `mirze/when.py` | Zamanı vaxt sözündən və mövzudan seçir |
| `mirze/spell.py` | Yazı səhvləri |
| `mirze/fix.py` | Etiketdən düzgün cümləyə və qaydaya |
| `mirze/sense.py` | Dil duyumu: öyrədilməmiş səhvi söz dəyişib yoxlamaqla tapır, cavabı yalnız "əmin deyiləm" olur |
| `mirze/notebook.py`, `mirze/noise_notebook.py` | Dəftər: təkrarlanan şübhələr təsdiqlənəndən sonra öyrətmə misalına çevrilir |
| `mirze/template.py`, `lessons/sablon.txt` | Şablonlar: Mirzə özü cümlə qurur, düzgün cavab əvvəldən bəllidir. Yeni şablon əlavə etmək üçün faylda bir sətir yazmaq bəsdir |
| `mirze/lesson.py` | `dərs`: Mirzə səhv cümlə verir, düzəlişi yoxlayır, qaydanı deyir, çətinlik çəkilən mövzunu daha çox soruşur |
| `lessons/defter.tsv` | Dəftərdən təsdiqlənmiş səhv növləri, şagird cümləsi olmadan |
| `mirze/check.py` | Hazır müəllim: cümləni yoxlayır |
| `mirze/play.py` | Terminalda sınaq: özün yaz, özün qiymət ver |
| `rules/az.yaml` | Qaydaların azərbaycanca izahı |
| `tests/` | İmtahan cümlələri və kodun öz yoxlaması |

## Öyrətmək

GitHub-da: Actions → Train → Run workflow.

Öz kompüterində:

```
pip install -r requirements.txt
python -m mirze.build_data
python -m mirze.train --minutes 45
python -m mirze.export
python -m mirze.sense      # dil duyumu, 23 MB, ayrıca fayldır
python -m mirze.evaluate
python -m mirze.play      # özün cümlə yaz, Mirzəni yoxla; içində: imtahan, təzə 1-5, köhnə 1-5, fayl test.txt, dəftər
```

## Lisenziya

Kod: MIT. Başqalarından götürülənlər: [THIRD_PARTY.md](THIRD_PARTY.md).
