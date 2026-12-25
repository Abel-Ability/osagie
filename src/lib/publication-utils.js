export function slugify(text) {
  return String(text || '')
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function publicationSlug(pub) {
  return slugify(pub?.title) || `publication-${pub?.id}`;
}

export function buildPublicationSlugMap(pubs) {
  const seen = new Map();
  return pubs.map(pub => {
    let slug = publicationSlug(pub);
    const count = seen.get(slug) || 0;
    seen.set(slug, count + 1);
    if (count > 0) slug = `${slug}-${slugify(String(pub.id)) || count + 1}`;
    return { pub, slug };
  });
}

export function doiUrl(doi) {
  const value = String(doi || '').trim();
  if (!value) return '';
  return /^https?:\/\//i.test(value) ? value : `https://doi.org/${value}`;
}

export function formatApaCitation(pub) {
  const parts = [`${pub.authors} (${pub.year}). ${pub.title}.`];
  let venue = pub.journal;
  if (pub.volume) venue += `, ${pub.volume}`;
  if (pub.pages) venue += `, ${pub.pages}`;
  parts.push(`${venue}.`);
  const url = doiUrl(pub.doi);
  if (url) parts.push(url);
  return parts.join(' ');
}

export function formatBibtexCitation(pub) {
  const firstAuthor = (String(pub.authors || '').split(/[,;&]/)[0] || 'author').trim().split(/\s+/).pop().replace(/[^a-zA-Z]/g, '').toLowerCase() || 'ref';
  const key = `${firstAuthor}${pub.year}_${pub.id}`;
  const fields = [
    `  author = {${pub.authors}},`,
    `  title = {${pub.title}},`,
    `  journal = {${pub.journal}},`,
    `  year = {${pub.year}},`,
  ];
  if (pub.volume) fields.push(`  volume = {${pub.volume}},`);
  if (pub.pages) fields.push(`  pages = {${pub.pages}},`);
  if (pub.doi) fields.push(`  doi = {${doiUrl(pub.doi)}},`);
  return `@article{${key},\n${fields.join('\n')}\n}`;
}
