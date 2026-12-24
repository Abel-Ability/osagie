import React, { useState, useEffect, useCallback } from 'react';
import { Layout, Plus, Trash2, RefreshCw, Save } from 'lucide-react';
import { cmsList, cmsAdd, cmsUpdate } from '@/lib/admin-auth';
import { clearCmsCache } from '@/lib/cms-client';
import { useToast } from '@/components/ui/use-toast';

const ITEM_SEP = '||';
const FIELD_SEP = '|';

const DEFAULT_TITLES = 'Lecturer;Geophysicist;GIS Specialist;Researcher;Consultant;Software Developer;Trainer';

const DEFAULT_OPENING =
  'Welcome to my personal academic and professional website. I am passionate about advancing knowledge through teaching, research, innovation, and professional consultancy. My work spans Geophysics, Geographic Information Systems (GIS), Remote Sensing, Data Analytics, Educational Technology, Scientific Programming, and Digital Solutions Development. This platform provides access to my publications, research projects, maps, software solutions, training opportunities, and professional services. I welcome collaborations, consultancy engagements, research partnerships, and capacity-building opportunities.';

const DEFAULT_BIO_1 =
  'Born in Benin City, Nigeria, where I spent childhood and teenage life. I also lived briefly in other parts of Nigeria. I benefited from a supporting family and from an environment of diverse culture and ideologies which provided opportunities for personal growth. My aim is to develop this approach to life and share it with others by my own positive example. I hope to inspire a creative and positive way of dealing with the various challenges that are part of our lives. The motto which sums up my approach to life is: <em>"A good life is one inspired by love and guided by knowledge"</em>.';

const DEFAULT_BIO_2 =
  'I resonate strongly with the words of Dr. John G. Hibben that "Education is the ability to meet life\'s situations." Since education is a transformative process, I believe in fostering an inclusive and stimulating learning environment that inspires intellectual curiosity and critical thinking. I am committed to cultivating a deep understanding of the natural world and inspiring a passion for scientific inquiry.';

const DEFAULT_TEACHING_DESCRIPTION =
  'Extensive experience teaching undergraduate and postgraduate courses in Physics and Geophysics, with a focus on practical applications, field methods, and computational techniques.';

const DEFAULT_QUALIFICATIONS = [
  { degree: 'PhD', field: 'Geophysics', institution: 'Universiti Sains Malaysia', year: '2020' },
  { degree: 'MSc', field: 'Geophysics', institution: 'Gyeongsang National University, South Korea', year: '2012' },
  { degree: 'BSc', field: 'Physics', institution: 'University of Abuja, Nigeria', year: '2003' },
];

const DEFAULT_ASSOCIATIONS =
  'Nigeria Institute of Physics (MNIP)\nSociety of Exploration Geophysicists (SEG)\nSociety of Geophysicists and Computational Geoscientists (SGCG)';

const DEFAULT_INTERESTS = [
  {
    name: 'Seismology',
    description:
      'Studying earthquakes and seismic wave propagation to better understand Earth\'s internal structure and dynamics. This involves analyzing earthquake records, monitoring fault activity, and estimating seismic hazards to support earthquake-resistant design and disaster preparedness. It also offers insight into how stress accumulates and is released within the crust.',
  },
  {
    name: 'Seismic Tomography',
    description:
      'Imaging the Earth\'s interior by inverting seismic travel times and waveforms for velocity structure. These models reveal sub-surface features such as subduction zones, mantle plumes, and crustal heterogeneities. The resulting images help constrain geological models and improve the interpretation of tectonic processes over broad regions.',
  },
  {
    name: 'Hydrogeophysics',
    description:
      'Applying geophysical methods to characterize aquifers and map subsurface water resources. Electrical resistivity, electromagnetic, and seismic techniques are integrated to estimate aquifer geometry, porosity, and water quality. This non-invasive approach reduces drilling costs and supports sustainable groundwater management.',
  },
  {
    name: 'Groundwater Exploration',
    description:
      'Locating and assessing groundwater reserves using non-invasive surface geophysical techniques. Combining geological knowledge with geophysical surveys and hydrogeological data helps identify promising borehole sites. This is especially valuable in semi-arid regions where reliable water supply is critical for communities and agriculture.',
  },
  {
    name: 'GIS',
    description:
      'Integrating spatial data and mapping tools for resource assessment, hazard analysis, and decision support. GIS enables layered analysis of geological, environmental, and demographic information to reveal patterns and relationships. It provides a powerful platform for visualizing complex spatial problems and guiding policy and planning decisions.',
  },
  {
    name: 'Remote Sensing',
    description:
      'Using satellite and aerial imagery to observe land cover, environmental change, and natural resources. Multispectral and radar datasets are analyzed to detect deforestation, urbanization, flooding, and mineral alteration zones. This provides broad, repeatable coverage that complements ground-based observations at regional scales.',
  },
  {
    name: 'Environmental Geophysics',
    description:
      'Detecting contamination and monitoring subsurface environmental conditions with geophysical surveys. Geophysical signatures help locate contaminant plumes, assess landfill integrity, and track groundwater quality over time. This supports environmental regulation, remediation planning, and the protection of sensitive ecosystems.',
  },
  {
    name: 'Potential Field Methods',
    description:
      'Interpreting gravity and magnetic data to map geological structures and mineral deposits. Because these methods respond to density and magnetic susceptibility contrasts, they are ideal for regional reconnaissance in basement terrains. They are widely used in mineral and oil exploration as well as in crustal-scale tectonic studies.',
  },
  {
    name: 'Scientific Programming',
    description:
      'Developing computational tools and scripts to model physical processes and process geophysical data. Programming in Python and related languages enables automation, efficient data handling, and reproducible research workflows. It bridges the gap between theoretical geophysics and practical, quantitative analysis.',
  },
  {
    name: 'Educational Technology',
    description:
      'Improving STEM teaching and learning through digital platforms, simulations, and e-learning tools. Interactive visualizations and virtual laboratories make abstract geophysical concepts more accessible and engaging. This work also explores how technology can widen access to quality education regardless of location.',
  },
];

// Each field: type, title, default, optional hint, optional columns (for list types).
const FIELDS = {
  siteName: { type: 'text', title: 'Name', default: 'Dr. Abel U. OSAGIE' },
  titles: {
    type: 'text',
    title: 'Roles (typewriter titles)',
    default: DEFAULT_TITLES,
    hint: 'Separate each role with a semicolon ( ; ).',
  },
  institution: { type: 'text', title: 'Institution', default: 'University of Abuja, Nigeria' },
  openingMessage: { type: 'textarea', title: 'Opening message', default: DEFAULT_OPENING },

  teachingYearsStat: {
    type: 'stat',
    title: 'Teaching years',
    default: { value: '20', suffix: '+', label: 'Years Teaching' },
  },
  publicationsCount: {
    type: 'stat',
    title: 'Publications',
    default: { value: '40', suffix: '+', label: 'Publications' },
  },
  softwareToolsCount: {
    type: 'stat',
    title: 'Software tools',
    default: { value: '30', suffix: '+', label: 'Software Tools' },
  },
  countriesServed: {
    type: 'stat',
    title: 'Countries served',
    default: { value: '8', suffix: '+', label: 'Countries Served' },
  },

  biographyParagraph1: {
    type: 'textarea',
    title: 'Biography — paragraph 1',
    default: DEFAULT_BIO_1,
    hint: 'Basic HTML tags such as <em>…</em> are allowed.',
  },
  biographyParagraph2: {
    type: 'textarea',
    title: 'Biography — paragraph 2',
    default: DEFAULT_BIO_2,
    hint: 'Basic HTML tags such as <em>…</em> are allowed.',
  },
  teachingYears: { type: 'text', title: 'Teaching years', default: '20+' },
  teachingDescription: {
    type: 'textarea',
    title: 'Teaching description',
    default: DEFAULT_TEACHING_DESCRIPTION,
  },
  qualifications: {
    type: 'list',
    title: 'Academic qualifications',
    default: DEFAULT_QUALIFICATIONS,
    columns: [
      { key: 'degree', label: 'Degree', placeholder: 'PhD' },
      { key: 'field', label: 'Field', placeholder: 'Geophysics' },
      { key: 'institution', label: 'Institution', placeholder: 'Universiti Sains Malaysia' },
      { key: 'year', label: 'Year', placeholder: '2020' },
    ],
  },
  associations: {
    type: 'lines',
    title: 'Professional associations',
    hint: 'One association per line.',
    default: DEFAULT_ASSOCIATIONS,
  },
  researchInterests: {
    type: 'list',
    title: 'Research interests',
    default: DEFAULT_INTERESTS,
    columns: [
      { key: 'name', label: 'Name', placeholder: 'Seismology' },
      { key: 'description', label: 'Description', placeholder: 'Short description', multiline: true },
    ],
  },
};

const GROUPS = [
  {
    title: 'Home — Hero',
    page: 'home',
    section: 'hero',
    fields: [
      { key: 'siteName', label: 'siteName' },
      { key: 'titles', label: 'titles' },
      { key: 'institution', label: 'institution' },
      { key: 'openingMessage', label: 'openingMessage' },
    ],
  },
  {
    title: 'Home — Stats Bar',
    page: 'home',
    section: 'stats',
    fields: [
      { key: 'teachingYearsStat', label: 'teachingYears' },
      { key: 'publicationsCount', label: 'publicationsCount' },
      { key: 'softwareToolsCount', label: 'softwareToolsCount' },
      { key: 'countriesServed', label: 'countriesServed' },
    ],
  },
  {
    title: 'About Page',
    page: 'about',
    section: '',
    fields: [
      { key: 'biographyParagraph1', label: 'biographyParagraph1' },
      { key: 'biographyParagraph2', label: 'biographyParagraph2' },
      { key: 'teachingYears', label: 'teachingYears' },
      { key: 'teachingDescription', label: 'teachingDescription' },
      { key: 'qualifications', label: 'qualifications' },
      { key: 'associations', label: 'associations' },
      { key: 'researchInterests', label: 'researchInterests' },
    ],
  },
];

function fieldKey(group, label) {
  return `${group.page}${FIELD_SEP}${group.section}${FIELD_SEP}${label}`;
}

function rowKey(row) {
  return `${row.Page || ''}${FIELD_SEP}${row.Section || ''}${FIELD_SEP}${row.Label || ''}`;
}

function cloneDefault(def) {
  if (Array.isArray(def.default)) return def.default.map(item => (typeof item === 'string' ? item : { ...item }));
  if (typeof def.default === 'object' && def.default !== null) return { ...def.default };
  return def.default;
}

function parseList(raw, columns) {
  return String(raw)
    .split(ITEM_SEP)
    .map(item => {
      const parts = item.split(FIELD_SEP);
      const obj = {};
      columns.forEach((col, i) => {
        obj[col.key] = parts[i] || '';
      });
      return obj;
    })
    .filter(item => Object.values(item).some(v => String(v).trim() !== ''));
}

function serializeList(items, columns) {
  return (items || [])
    .filter(item => columns.some(col => String(item[col.key] || '').trim() !== ''))
    .map(item => columns.map(col => String(item[col.key] || '').replace(/\|\|/g, '').replace(/\|/g, '/')).join(FIELD_SEP))
    .join(ITEM_SEP);
}

function parseStat(raw, fallback) {
  if (!raw) return fallback ? { ...fallback } : { value: '', suffix: '', label: '' };
  const parts = String(raw).split(FIELD_SEP);
  return { value: parts[0] ?? '', suffix: parts[1] ?? '', label: parts[2] ?? '' };
}

function parseValue(def, raw, exists) {
  const hasValue = exists && raw !== undefined && raw !== null && String(raw) !== '';
  if (def.type === 'text' || def.type === 'textarea') {
    return exists ? String(raw ?? '') : def.default;
  }
  if (def.type === 'lines') {
    if (!exists) return def.default;
    return String(raw || '')
      .split(';')
      .map(s => s.trim())
      .filter(Boolean)
      .join('\n');
  }
  if (def.type === 'stat') {
    if (!exists) return { ...def.default };
    return parseStat(raw, null);
  }
  if (def.type === 'list') {
    if (!exists) return cloneDefault(def);
    if (!hasValue) return [];
    return parseList(raw, def.columns);
  }
  return '';
}

function serializeValue(def, value) {
  if (def.type === 'text' || def.type === 'textarea') return String(value ?? '');
  if (def.type === 'lines') {
    return String(value || '')
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean)
      .join(';');
  }
  if (def.type === 'stat') {
    return `${value.value ?? ''}${FIELD_SEP}${value.suffix ?? ''}${FIELD_SEP}${value.label ?? ''}`;
  }
  if (def.type === 'list') return serializeList(value, def.columns);
  return '';
}

function buildValues(rows) {
  const rowMap = new Map((rows || []).map(row => [rowKey(row), row]));
  const values = {};
  GROUPS.forEach(group => {
    group.fields.forEach(({ key, label }) => {
      const def = FIELDS[key];
      const k = fieldKey(group, label);
      const row = rowMap.get(k);
      values[k] = parseValue(def, row ? row.Value : undefined, Boolean(row));
    });
  });
  return values;
}

function StatusMessage({ status }) {
  if (!status) return null;
  return (
    <div
      role="alert"
      className={`rounded-md border px-3 py-2 text-sm ${
        status.type === 'error'
          ? 'border-destructive/40 bg-destructive/10 text-destructive'
          : 'border-primary/40 bg-primary/10 text-foreground'
      }`}
    >
      {status.message}
    </div>
  );
}

const inputClass =
  'w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-gold';

export default function SiteContentEditor({ token }) {
  const { toast } = useToast();
  const [rows, setRows] = useState([]);
  const [values, setValues] = useState(() => buildValues([]));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setStatus(null);
    try {
      const data = await cmsList('Site_Content');
      if (data?.success) {
        const items = data.items || [];
        setRows(items);
        setValues(buildValues(items));
      } else {
        setStatus({ type: 'error', message: data?.message || 'Could not load site content.' });
      }
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      toast({ title: 'Load failed', description: err.message, variant: 'destructive' });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => { load(); }, [load]);

  const setValue = (key, next) => setValues(prev => ({ ...prev, [key]: next }));

  const handleSave = async event => {
    event.preventDefault();
    setStatus(null);
    setSaving(true);
    const rowMap = new Map(rows.map(row => [rowKey(row), row]));
    const ops = [];
    GROUPS.forEach(group => {
      group.fields.forEach(({ key, label }, index) => {
        const def = FIELDS[key];
        const k = fieldKey(group, label);
        const serialized = serializeValue(def, values[k]);
        const existing = rowMap.get(k);
        if (existing) {
          if (serialized !== String(existing.Value ?? '')) {
            ops.push({ type: 'update', id: existing.Id, value: serialized });
          }
        } else if (serialized !== serializeValue(def, cloneDefault(def))) {
          ops.push({
            type: 'add',
            page: group.page,
            section: group.section,
            label,
            value: serialized,
            order: index + 1,
          });
        }
      });
    });

    if (ops.length === 0) {
      setSaving(false);
      setStatus({ type: 'success', message: 'No changes to save.' });
      return;
    }

    let failed = null;
    try {
      for (const op of ops) {
        const res =
          op.type === 'update'
            ? await cmsUpdate(token, 'Site_Content', op.id, { Value: op.value })
            : await cmsAdd(token, 'Site_Content', {
                Page: op.page,
                Section: op.section,
                Label: op.label,
                Value: op.value,
                Active: 'yes',
                Order: op.order,
              });
        if (!res?.success) {
          failed = res?.message || 'Could not save a field.';
          break;
        }
      }
    } catch (err) {
      failed = err.message;
    }

    clearCmsCache('Site_Content');
    if (failed) {
      setStatus({ type: 'error', message: failed });
      toast({ title: 'Save failed', description: failed, variant: 'destructive' });
    } else {
      setStatus({ type: 'success', message: 'Site content saved. Public pages update within about a minute.' });
      toast({ title: 'Saved', description: 'Site content saved.' });
    }
    setSaving(false);
    await load();
  };

  const renderField = (group, { key, label }) => {
    const def = FIELDS[key];
    const k = fieldKey(group, label);
    const value = values[k];

    if (def.type === 'textarea') {
      return (
        <div key={k} className="space-y-1.5">
          <label htmlFor={k} className="block text-sm font-medium">{def.title}</label>
          <textarea
            id={k}
            rows={def.default.length > 180 ? 5 : 3}
            value={value || ''}
            onChange={e => setValue(k, e.target.value)}
            className={`${inputClass} leading-relaxed`}
          />
          {def.hint && <p className="text-xs text-muted-foreground">{def.hint}</p>}
        </div>
      );
    }

    if (def.type === 'text') {
      return (
        <div key={k} className="space-y-1.5">
          <label htmlFor={k} className="block text-sm font-medium">{def.title}</label>
          <input
            id={k}
            type="text"
            value={value || ''}
            onChange={e => setValue(k, e.target.value)}
            className={inputClass}
          />
          {def.hint && <p className="text-xs text-muted-foreground">{def.hint}</p>}
        </div>
      );
    }

    if (def.type === 'lines') {
      return (
        <div key={k} className="space-y-1.5">
          <label htmlFor={k} className="block text-sm font-medium">{def.title}</label>
          <textarea
            id={k}
            rows={4}
            value={value || ''}
            onChange={e => setValue(k, e.target.value)}
            className={`${inputClass} leading-relaxed`}
          />
          {def.hint && <p className="text-xs text-muted-foreground">{def.hint}</p>}
        </div>
      );
    }

    if (def.type === 'stat') {
      const stat = value || { value: '', suffix: '', label: '' };
      const updateStat = patch => setValue(k, { ...stat, ...patch });
      return (
        <div key={k} className="space-y-1.5">
          <span className="block text-sm font-medium">{def.title}</span>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              type="text"
              aria-label={`${def.title} value`}
              placeholder="Value (e.g. 20)"
              value={stat.value}
              onChange={e => updateStat({ value: e.target.value })}
              className={inputClass}
            />
            <input
              type="text"
              aria-label={`${def.title} suffix`}
              placeholder="Suffix (e.g. +)"
              value={stat.suffix}
              onChange={e => updateStat({ suffix: e.target.value })}
              className={inputClass}
            />
            <input
              type="text"
              aria-label={`${def.title} label`}
              placeholder="Label (e.g. Years Teaching)"
              value={stat.label}
              onChange={e => updateStat({ label: e.target.value })}
              className={inputClass}
            />
          </div>
        </div>
      );
    }

    if (def.type === 'list') {
      const items = Array.isArray(value) ? value : [];
      const updateItem = (idx, colKey, colValue) => {
        const next = items.map((item, i) => (i === idx ? { ...item, [colKey]: colValue } : item));
        setValue(k, next);
      };
      const emptyItem = () => {
        const obj = {};
        def.columns.forEach(col => { obj[col.key] = ''; });
        return obj;
      };
      return (
        <div key={k} className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium">{def.title}</span>
            <button
              type="button"
              onClick={() => setValue(k, [...items, emptyItem()])}
              className="inline-flex items-center gap-1 text-xs text-gold hover:underline"
            >
              <Plus className="w-3.5 h-3.5" /> Add item
            </button>
          </div>
          {items.length === 0 && (
            <p className="text-xs text-muted-foreground">No items. Add one to show it on the page.</p>
          )}
          <div className="space-y-2">
            {items.map((item, idx) => (
              <div key={idx} className="rounded-lg border border-border p-3 space-y-2 bg-muted/30">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {def.columns.filter(col => !col.multiline).map(col => (
                    <div key={col.key} className="space-y-1">
                      <label className="block text-xs text-muted-foreground">{col.label}</label>
                      <input
                        type="text"
                        placeholder={col.placeholder}
                        value={item[col.key] || ''}
                        onChange={e => updateItem(idx, col.key, e.target.value)}
                        className={inputClass}
                      />
                    </div>
                  ))}
                </div>
                {def.columns.filter(col => col.multiline).map(col => (
                  <div key={col.key} className="space-y-1">
                    <label className="block text-xs text-muted-foreground">{col.label}</label>
                    <textarea
                      rows={3}
                      placeholder={col.placeholder}
                      value={item[col.key] || ''}
                      onChange={e => updateItem(idx, col.key, e.target.value)}
                      className={`${inputClass} leading-relaxed`}
                    />
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => setValue(k, items.filter((_, i) => i !== idx))}
                  className="inline-flex items-center gap-1 text-xs text-destructive hover:underline"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Remove
                </button>
              </div>
            ))}
          </div>
        </div>
      );
    }

    return null;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h2 className="font-heading text-2xl font-bold mb-1 flex items-center gap-2">
            <Layout className="w-5 h-5 text-gold" /> Site Content
          </h2>
          <p className="text-sm text-muted-foreground">
            Edit the text shown on the Home and About pages. Empty fields keep the page default.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading || saving}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors disabled:opacity-60 self-start"
        >
          <RefreshCw className="w-4 h-4" /> Reload
        </button>
      </div>

      <StatusMessage status={status} />

      {loading ? (
        <p className="p-6 text-sm text-muted-foreground bg-card border border-border rounded-xl">Loading site content…</p>
      ) : (
        <form onSubmit={handleSave} className="space-y-6">
          {GROUPS.map(group => (
            <div key={group.title} className="bg-card border border-border rounded-xl p-6 space-y-5">
              <h3 className="font-heading text-lg font-semibold">{group.title}</h3>
              {group.fields.map(field => renderField(group, field))}
            </div>
          ))}
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-gold text-navy font-semibold text-sm rounded-md hover:bg-gold/90 transition-colors disabled:opacity-60"
          >
            <Save className="w-4 h-4" /> {saving ? 'Saving…' : 'Save Changes'}
          </button>
        </form>
      )}
    </div>
  );
}
