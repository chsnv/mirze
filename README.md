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

Sınaqdadır. A1 səviyyəsinin 21 modulu öyrədilib: indiki zamandan phrasal verb-lərə qədər.

**Əvvəl görmədiyi 945 səhv cümlədən 805-ni ilk cavabda düz edir (90-dan 77). 315 düzgün cümlədən 314-nə toxunmur.** Hədəf 90-dan 89-dur, hələ çatmayıb.

| | Nəticə |
|---|---|
| Ən güclü modullar | 7 (can, must): 45-dən 45; 6 (gələcək) və 19 (if, who): 45-dən 42 |
| Ən zəif modullar | 9 (köməkçi fellər, "isn't it?"): 45-dən 32; 14 (əvəzliklər): 45-dən 34 |
| Düzgün cümlələrə boş yerə toxunur | 10 000-dən 95-nə |
| Ölçü | model 14 MB, dil duyumu ilə 38 MB |
| Sürət | bir cümlə təxminən 5,5 ms (i5-12450H, bir nüvə) |
| Yaddaş | bütün proqram təxminən 115 MB |

21 modulun hər birinin nəticəsi: [CHANGELOG.md](CHANGELOG.md).

Bilinən problemlər:

- Bir cümlədə üç və daha çox səhv olanda çox vaxt hamısını düzəltmir.
- "The coat of Leyla" → "Leyla's coat" kimi bütöv yenidən qurulan cümlələri bacarmır.
- A2-dən yuxarı mövzular öyrədilməyib.
- Sıxılmış model bəzi prosessorlarda səhvləri görmür. GitHub-ın serverində belə olub.
- Qaydaların izahları (`rules/az.yaml`) qaralamadır.

## İşlətmək

Hazır model [Releases](https://github.com/chsnv/mirze/releases) səhifəsindədir. Öyrətmək lazım deyil, video kart da lazım deyil.

```
git clone https://github.com/chsnv/mirze && cd mirze
curl -LO https://github.com/chsnv/mirze/releases/download/v0.8/mirze-0.8.zip
unzip mirze-0.8.zip -d out
pip install numpy onnxruntime tokenizers pyyaml
python -m mirze.check "She is more taller from me."
python -m mirze.play
```

## Necə qurulub

| Fayl | İşi |
|---|---|
| `mirze/noise.py` | Düzgün cümləni azərbaycanlının etdiyi səhvə çevirir: "two brother", "taller from me", "I am agree" |
| `mirze/noise_*.py` | Hər modulun öz səhvləri: keçmiş zaman, passiv, suallar, ön sözlər və s. |
| `mirze/build_data.py` | Tatoeba cümlələrindən öyrətmə məlumatı və söz formaları cədvəli |
| `mirze/train.py`, `mirze/export.py` | Öyrədir, 8 bitə sıxır |
| `mirze/mix.py` | İki öyrədilmiş modelin çəkilərini bir modeldə birləşdirir |
| `mirze/grammar.py` | Dəyişməyən qrammatika qaydaları, kodla |
| `mirze/tricky.py` | Çaşdırıcı hallar: söz sırası, its / it's, qısa cavab, əvvəlki cümlə |
| `mirze/when.py` | Zamanı vaxt sözündən və mövzudan seçir |
| `mirze/a1.py`, `mirze/past.py`, `mirze/wave1.py` | Modulların dəyişməyən qaydaları |
| `mirze/sure.py` | Hər düzəliş növü üçün: model nə qədər əmin olanda danışsın |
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

GitHub-da: Actions → Train side by side → Run workflow (16 maşın yan-yana, iki saata yaxın). Tək maşında: Train.

Öz kompüterində:

```
pip install -r requirements.txt
python -m mirze.build_data
python -m mirze.train --minutes 45
python -m mirze.export
python -m mirze.sense      # dil duyumu, 23 MB, ayrıca fayldır
python -m mirze.sure       # əminlik hədləri
python -m mirze.evaluate
python -m mirze.play      # özün cümlə yaz, Mirzəni yoxla; içində: imtahan, təzə 1-5, köhnə 1-5, fayl test.txt, dəftər
```

## Lisenziya

Kod: MIT. Başqalarından götürülənlər: [THIRD_PARTY.md](THIRD_PARTY.md).
