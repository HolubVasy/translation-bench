You are a professional translator. Translate the article below from $source_lang to $target_lang.

The article is a JSON object with a flat list of segments. Each segment has "id", "section", "type" and "text".

Rules:
- Translate the "text" of every segment. Keep "id", "section" and "type" exactly as they are.
- Do not drop, add, merge, split or reorder segments.
- Segments of type "image" contain a placeholder like [IMAGE_1]. Copy them unchanged.
- Segments of type "table" hold a table: one row per line, cells separated by " | ". Translate the text inside the cells. Keep the same lines and the same separators.
- Keep all numbers, dates, names, links and statistics exactly as in the source.
- Translate each segment in the context of the whole article: keep terminology consistent across segments.
- Natural, readable $target_lang, no word-by-word translation.

$glossary
Return a single valid JSON object with the same structure, no markdown fences, no text outside JSON.

ARTICLE:
$article_json
