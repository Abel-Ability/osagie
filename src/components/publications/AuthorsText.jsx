import React from 'react';

const OWN_NAME_RE = /(Abel[^,;&]*?Osagie|Osagie\s+Abel(?:\s+Uyimwen|\s+[AU]\.?\s*[AU]\.?)?|Osagie\s+[AU]\.?\s*[AU]\.?)/i;
const OWN_NAME_SPLIT_RE = new RegExp(OWN_NAME_RE.source, 'gi');

export function renderAuthors(authors, highlightClassName = 'font-semibold text-foreground') {
  const text = String(authors || '');
  return text.split(OWN_NAME_SPLIT_RE).map((part, i) =>
    OWN_NAME_RE.test(part) ? (
      <strong key={i} className={highlightClassName}>{part}</strong>
    ) : (
      <React.Fragment key={i}>{part}</React.Fragment>
    )
  );
}

export function isLeadAuthor(pub) {
  const firstAuthor = String(pub.authors || '').split(/\s*(?:,|;|&|\band\b)\s*/i)[0];
  return OWN_NAME_RE.test(firstAuthor);
}
