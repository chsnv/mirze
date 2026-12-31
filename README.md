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

İlk versiyadır, hələ sınaqdadır. İmtahan əllə yazılmış 150 cümlədir (`tests/sentences.tsv`), model onları öyrənərkən görməyib.

| | Nəticə |
|---|---|
| Səhv cümlələr | 90-dan 67-si tam düzəlir |
| Düzgün cümlələr | 60-dan ən çoxu 1-nə boş yerə toxunur |
| Ölçü | 14 MB |
| Sürət | bir cümlə təxminən 1,5 ms (i5-12450H, bir nüvə) |

Bilinən problemlər:

- Sıxılmış model bəzi prosessorlarda səhvləri görmür. GitHub-ın serverində belə olub.
- Bəzən olmayan söz yazır: "have went" → "have wented".
- Qaydaların izahları (`rules/az.yaml`) qaralamadır.

## Necə qurulub

| Fayl | İşi |
|---|---|
| `mirze/noise.py` | Düzgün cümləni azərbaycanlının etdiyi səhvə çevirir: "two brother", "taller from me", "I am agree" |
| `mirze/build_data.py` | Tatoeba cümlələrindən öyrətmə məlumatı və söz formaları cədvəli |
| `mirze/train.py`, `mirze/export.py` | Öyrədir, 8 bitə sıxır |
| `mirze/fix.py` | Etiketdən düzgün cümləyə və qaydaya |
| `mirze/check.py` | Hazır müəllim: cümləni yoxlayır |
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
python -m mirze.evaluate
python -m mirze.play      # özün cümlə yaz, Mirzəni yoxla
```

## Lisenziya

Kod: MIT. Başqalarından götürülənlər: [THIRD_PARTY.md](THIRD_PARTY.md).
