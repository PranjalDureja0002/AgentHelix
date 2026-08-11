import {
  siAnthropic,
  siApacheairflow,
  siApachekafka,
  siApachespark,
  siClickhouse,
  siDatabricks,
  siElasticsearch,
  siGooglebigquery,
  siGooglecloud,
  siGooglegemini,
  siHuggingface,
  siLooker,
  siMariadb,
  siMistralai,
  siMongodb,
  siMysql,
  siOllama,
  siPostgresql,
  siRedis,
  siSap,
  siSnowflake,
  siSqlite,
} from 'simple-icons'

import { cx } from './ui'

/**
 * A provider's own mark, wherever the product names that provider.
 *
 * **Where a brand's icon is not here, it is missing on purpose.** simple-icons
 * has removed OpenAI, AWS (including S3 and DynamoDB), Microsoft/Azure, Oracle
 * and Salesforce (including Tableau) at those companies' request.
 * Reproducing a mark a brand-icon project was asked to take down would be a worse decision than not having it, so those providers get a
 * **lettermark on their own brand colour** instead — recognisable, consistent
 * with the rest of the set, and nobody's trademark redrawn from memory.
 *
 * The colour is kept even where the glyph is absent, because at 20px in a list
 * the colour is what the eye actually sorts by. A wall of identical grey tiles
 * is the thing this component exists to prevent.
 *
 * **Our own objects are not brands.** A Lake, a Product, an Ontology and an
 * Atlas get a consistent icon language in the PwC ramp — never a logo, because
 * inventing a logo for a noun is how a product ends up with forty of them.
 */

interface Brand {
  label: string
  hex: string
  /** A simple-icons record: `{ title, hex, path }`. */
  icon?: { path: string; title: string }
  /** Used when the mark is unavailable. One or two characters, never three. */
  letters?: string
}

/**
 * Keyed by what the platform actually stores — a connector `kind`, a model
 * `provider` id. Aliases are listed rather than normalised at the call site, so
 * a screen never has to know that `azure_openai` and `azure` are the same tile.
 */
const BRANDS: Record<string, Brand> = {
  // ---- databases and warehouses ----
  postgres: { label: 'PostgreSQL', hex: '#4169E1', icon: siPostgresql },
  postgresql: { label: 'PostgreSQL', hex: '#4169E1', icon: siPostgresql },
  mysql: { label: 'MySQL', hex: '#4479A1', icon: siMysql },
  mariadb: { label: 'MariaDB', hex: '#003545', icon: siMariadb },
  mongodb: { label: 'MongoDB', hex: '#47A248', icon: siMongodb },
  sqlite: { label: 'SQLite', hex: '#003B57', icon: siSqlite },
  redis: { label: 'Redis', hex: '#FF4438', icon: siRedis },
  snowflake: { label: 'Snowflake', hex: '#29B5E8', icon: siSnowflake },
  databricks: { label: 'Databricks', hex: '#FF3621', icon: siDatabricks },
  bigquery: { label: 'BigQuery', hex: '#669DF6', icon: siGooglebigquery },
  clickhouse: { label: 'ClickHouse', hex: '#FFCC01', icon: siClickhouse },
  dynamodb: { label: 'DynamoDB', hex: '#4053D6', letters: 'DB' },
  elasticsearch: { label: 'Elasticsearch', hex: '#005571', icon: siElasticsearch },

  // Absent from simple-icons — removed at the trademark holder's request.
  oracle: { label: 'Oracle', hex: '#C74634', letters: 'O' },
  sqlserver: { label: 'SQL Server', hex: '#CC2927', letters: 'SQL' },
  redshift: { label: 'Redshift', hex: '#8C4FFF', letters: 'RS' },
  synapse: { label: 'Synapse', hex: '#0078D4', letters: 'SY' },

  // ---- object stores and files ----
  s3: { label: 'Amazon S3', hex: '#569A31', letters: 'S3' },
  gcs: { label: 'Cloud Storage', hex: '#4285F4', icon: siGooglecloud },
  adls: { label: 'ADLS', hex: '#0078D4', letters: 'AD' },
  azureblob: { label: 'Azure Blob', hex: '#0078D4', letters: 'AZ' },

  // ---- streaming and pipelines ----
  kafka: { label: 'Apache Kafka', hex: '#231F20', icon: siApachekafka },
  airflow: { label: 'Airflow', hex: '#017CEE', icon: siApacheairflow },
  spark: { label: 'Spark', hex: '#E25A1C', icon: siApachespark },
  dbt: { label: 'dbt', hex: '#FF694B', letters: 'dbt' },

  // ---- BI ----
  tableau: { label: 'Tableau', hex: '#E97627', letters: 'TB' },
  looker: { label: 'Looker', hex: '#4285F4', icon: siLooker },
  powerbi: { label: 'Power BI', hex: '#F2C811', letters: 'BI' },

  // ---- business systems ----
  sap: { label: 'SAP', hex: '#0FAAFF', icon: siSap },
  salesforce: { label: 'Salesforce', hex: '#00A1E0', letters: 'SF' },
  workday: { label: 'Workday', hex: '#F38B00', letters: 'W' },
  servicenow: { label: 'ServiceNow', hex: '#62D84E', letters: 'SN' },

  // ---- model providers ----
  openai: { label: 'OpenAI', hex: '#412991', letters: 'AI' },
  azure_openai: { label: 'Azure OpenAI', hex: '#0078D4', letters: 'AZ' },
  azure: { label: 'Azure', hex: '#0078D4', letters: 'AZ' },
  anthropic: { label: 'Anthropic', hex: '#191919', icon: siAnthropic },
  google: { label: 'Google', hex: '#4285F4', icon: siGooglecloud },
  vertex: { label: 'Vertex AI', hex: '#4285F4', icon: siGooglecloud },
  gemini: { label: 'Gemini', hex: '#8E75B2', icon: siGooglegemini },
  mistral: { label: 'Mistral AI', hex: '#FA520F', icon: siMistralai },
  ollama: { label: 'Ollama', hex: '#000000', icon: siOllama },
  huggingface: { label: 'Hugging Face', hex: '#FFD21E', icon: siHuggingface },
  cohere: { label: 'Cohere', hex: '#39594D', letters: 'CO' },
  bedrock: { label: 'Bedrock', hex: '#01A88D', letters: 'BR' },
  groq: { label: 'Groq', hex: '#F55036', letters: 'GQ' },
}

/** Spellings the platform stores that are the same product. */
const ALIASES: Record<string, string> = {
  psql: 'postgres',
  pg: 'postgres',
  mongo: 'mongodb',
  objectstore: 's3',
  aws_s3: 's3',
  'azure-openai': 'azure_openai',
  azureopenai: 'azure_openai',
  openai_compatible: 'openai',
  gcp: 'google',
  googlecloud: 'google',
  mssql: 'sqlserver',
  'sql-server': 'sqlserver',
}

export function resolveBrand(kind?: string | null): Brand | null {
  if (!kind) return null
  const k = String(kind).toLowerCase().replace(/\s+/g, '')
  return BRANDS[k] ?? BRANDS[ALIASES[k] ?? ''] ?? null
}

/** `#4169E1` + 0.10 → `#4169E11a`. Keeps alpha maths out of the markup. */
function tint(hex: string, alpha: number): string {
  const a = Math.round(Math.max(0, Math.min(1, alpha)) * 255)
  return `${hex}${a.toString(16).padStart(2, '0')}`
}

export function BrandMark({
  kind,
  size = 20,
  variant = 'tile',
  className,
  label,
}: {
  kind?: string | null
  size?: number
  /** `tile` for lists and cards; `bare` for inline and on-canvas use. */
  variant?: 'tile' | 'bare'
  className?: string
  /** Overrides the accessible name. Pass `''` where a text label sits beside it. */
  label?: string
}) {
  const brand = resolveBrand(kind)
  const name = label ?? brand?.label ?? String(kind ?? 'source')
  const hex = brand?.hex ?? '#7D7D7D'
  const glyph = Math.round(size * (variant === 'tile' ? 0.56 : 1))

  const inner = brand?.icon ? (
    <svg
      width={glyph}
      height={glyph}
      viewBox="0 0 24 24"
      fill={hex}
      aria-hidden
      focusable="false"
    >
      <path d={brand.icon.path} />
    </svg>
  ) : (
    <span
      aria-hidden
      style={{
        color: hex,
        // Two characters at 0.34 of the tile, one at 0.44 — a single letter set
        // at the two-character size looks lost in the middle of the tile.
        fontSize: Math.round(size * ((brand?.letters ?? '?').length > 1 ? 0.34 : 0.44)),
        fontWeight: 700,
        letterSpacing: '-0.02em',
        lineHeight: 1,
      }}
    >
      {brand?.letters ?? (name[0] ?? '?').toUpperCase()}
    </span>
  )

  if (variant === 'bare') {
    return (
      <span
        className={cx('inline-grid place-items-center', className)}
        style={{ width: size, height: size }}
        role={label === '' ? undefined : 'img'}
        aria-label={label === '' ? undefined : name}
        aria-hidden={label === '' ? true : undefined}
        title={name}
      >
        {inner}
      </span>
    )
  }

  return (
    <span
      className={cx('inline-grid shrink-0 place-items-center rounded-[7px] border', className)}
      style={{
        width: size,
        height: size,
        // A tint of the brand's own colour rather than a flat grey: at 20px in
        // a list of eighty connectors, colour is what the eye sorts by long
        // before it reads the glyph.
        background: tint(hex, 0.09),
        borderColor: tint(hex, 0.2),
      }}
      role={label === '' ? undefined : 'img'}
      aria-label={label === '' ? undefined : name}
      aria-hidden={label === '' ? true : undefined}
      title={name}
    >
      {inner}
    </span>
  )
}

/** Every brand the product can draw — for a marketplace grid or a picker. */
export function knownBrands(): Array<{ key: string; brand: Brand }> {
  return Object.entries(BRANDS)
    .filter(([k]) => !ALIASES[k])
    .map(([key, brand]) => ({ key, brand }))
    .sort((a, b) => a.brand.label.localeCompare(b.brand.label))
}

// ---------------------------------------------------------------------------
//  Our own objects
// ---------------------------------------------------------------------------
/**
 * A Lake is not a brand, and neither is a Product, an Ontology or an Atlas.
 *
 * They get a consistent glyph in the PwC ramp rather than a logo, because
 * inventing a logo for a noun is how a product ends up with forty of them and
 * no way to tell which is which. One shape per concept, one colour per family,
 * and the same pair everywhere the noun appears.
 *
 * Colours are drawn from the PwC accent set (`#D04A02` tangerine, `#EB8C00`
 * orange, `#FFB600` yellow, `#7D7D7D` grey) plus the two ink steps — never
 * arbitrary hues, and never `#FF5100`, which is reserved for large geometry.
 */
export const OBJECT_MARKS: Record<
  string,
  { label: string; hex: string; glyph: 'layers' | 'box' | 'graph' | 'book' | 'rule' | 'ruler' | 'doc' | 'agent' | 'brain' }
> = {
  lake: { label: 'Context Lake', hex: '#D04A02', glyph: 'layers' },
  product: { label: 'Context Product', hex: '#B03E02', glyph: 'box' },
  ontology: { label: 'Ontology', hex: '#EB8C00', glyph: 'graph' },
  atlas: { label: 'Atlas', hex: '#7D7D7D', glyph: 'book' },
  agent: { label: 'Agent', hex: '#4d5560', glyph: 'agent' },
  model: { label: 'Model', hex: '#383f48', glyph: 'brain' },

  // Concept types, sharing the family colours above so a Metric reads as
  // ontology-family wherever it appears.
  Entity: { label: 'Entity', hex: '#EB8C00', glyph: 'graph' },
  Metric: { label: 'Metric', hex: '#EB8C00', glyph: 'ruler' },
  'Business Rule': { label: 'Business Rule', hex: '#B03E02', glyph: 'rule' },
  'Decision Rule': { label: 'Decision Rule', hex: '#B03E02', glyph: 'rule' },
  'Glossary Term': { label: 'Glossary Term', hex: '#7D7D7D', glyph: 'book' },
  Document: { label: 'Document', hex: '#7D7D7D', glyph: 'doc' },
  'Source Table': { label: 'Source Table', hex: '#4d5560', glyph: 'box' },
  Skill: { label: 'Skill', hex: '#D04A02', glyph: 'brain' },
}

const GLYPH_PATHS: Record<string, string> = {
  layers: 'M12 2 2 7l10 5 10-5-10-5ZM2 12l10 5 10-5M2 17l10 5 10-5',
  box: 'M21 8v8l-9 5-9-5V8l9-5 9 5ZM3 8l9 5 9-5M12 13v8',
  graph: 'M12 5a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM5 22a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM19 22a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM12 5v6M12 11 5 18M12 11l7 7',
  book: 'M4 4v15a2 2 0 0 0 2 2h14V6H6a2 2 0 0 1-2-2ZM4 4a2 2 0 0 1 2-2h14v4',
  rule: 'M12 2 3 6v6c0 5 3.8 9.4 9 10 5.2-.6 9-5 9-10V6l-9-4ZM9 12l2 2 4-4',
  ruler: 'M3 17h18M6 17V9M11 17V5M16 17v-6M21 17v-3',
  doc: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6ZM14 2v6h6M8 13h8M8 17h5',
  agent: 'M12 3a4 4 0 0 1 4 4v1h1a3 3 0 0 1 3 3v4a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5v-4a3 3 0 0 1 3-3h1V7a4 4 0 0 1 4-4ZM9 13h.01M15 13h.01',
  brain: 'M9 3a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 1 5 3 3 0 0 0 4 3h1V3H9ZM15 3a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-1 5 3 3 0 0 1-4 3h-1V3h1Z',
}

export function ObjectMark({
  kind,
  size = 20,
  variant = 'tile',
  className,
  label,
}: {
  kind: string
  size?: number
  variant?: 'tile' | 'bare'
  className?: string
  label?: string
}) {
  const mark = OBJECT_MARKS[kind] ?? OBJECT_MARKS[kind?.toLowerCase?.() ?? ''] ?? {
    label: kind,
    hex: '#7D7D7D',
    glyph: 'box' as const,
  }
  const name = label ?? mark.label
  const glyph = Math.round(size * (variant === 'tile' ? 0.56 : 1))

  const svg = (
    <svg
      width={glyph}
      height={glyph}
      viewBox="0 0 24 24"
      fill="none"
      stroke={mark.hex}
      strokeWidth={1.7}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      focusable="false"
    >
      <path d={GLYPH_PATHS[mark.glyph] ?? GLYPH_PATHS.box} />
    </svg>
  )

  if (variant === 'bare') {
    return (
      <span
        className={cx('inline-grid place-items-center', className)}
        style={{ width: size, height: size }}
        title={name}
        aria-hidden={label === '' ? true : undefined}
        role={label === '' ? undefined : 'img'}
        aria-label={label === '' ? undefined : name}
      >
        {svg}
      </span>
    )
  }

  return (
    <span
      className={cx('inline-grid shrink-0 place-items-center rounded-[7px] border', className)}
      style={{
        width: size,
        height: size,
        background: tint(mark.hex, 0.08),
        borderColor: tint(mark.hex, 0.18),
      }}
      title={name}
      aria-hidden={label === '' ? true : undefined}
      role={label === '' ? undefined : 'img'}
      aria-label={label === '' ? undefined : name}
    >
      {svg}
    </span>
  )
}
