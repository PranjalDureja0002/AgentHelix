// Enterprise connector catalogue. `logo` maps to a simple-icons slug (rendered
// in brand color); connectors without one get a colored fallback tile.
// `available: true` connectors are wired end-to-end in the MVP.
export type Connector = {
  name: string
  logo?: string
  color?: string
  available?: boolean
  kind?: 'postgres' | 'files'
  note?: string
}
export type Category = { title: string; blurb: string; connectors: Connector[] }

export const CATALOG: Category[] = [
  {
    title: 'Databases & Warehouses',
    blurb: 'Read schemas and rows in place — never copied.',
    connectors: [
      { name: 'PostgreSQL', logo: 'postgresql', available: true, kind: 'postgres' },
      { name: 'MySQL', logo: 'mysql', color: '#4479A1' },
      { name: 'MongoDB', logo: 'mongodb', color: '#47A248' },
      { name: 'Snowflake', logo: 'snowflake', color: '#29B5E8' },
      { name: 'Google BigQuery', logo: 'googlebigquery', color: '#669DF6' },
      { name: 'Amazon Redshift', color: '#8C4FFF' },
      { name: 'Databricks', color: '#FF3621' },
      { name: 'Oracle', color: '#F80000' },
    ],
  },
  {
    title: 'Cloud Storage & Files',
    blurb: 'Documents, spreadsheets and PDFs from a folder or the cloud.',
    connectors: [
      { name: 'Local Files · PDF / Excel / CSV', color: '#2f6dff', available: true, kind: 'files' },
      { name: 'Amazon S3', color: '#569A31' },
      { name: 'Google Drive', logo: 'googledrive', color: '#4285F4' },
      { name: 'Dropbox', logo: 'dropbox', color: '#0061FF' },
      { name: 'Box', logo: 'box', color: '#0061D5' },
      { name: 'Azure Blob Storage', color: '#0089D6' },
      { name: 'Office 365 OneDrive', color: '#0078D4' },
      { name: 'SharePoint', color: '#0078D4' },
    ],
  },
  {
    title: 'Enterprise Apps & CRM',
    blurb: 'Systems of record for customers, tickets and process.',
    connectors: [
      { name: 'SAP', logo: 'sap', color: '#0FAAFF' },
      { name: 'SAP IDoc', logo: 'sap', color: '#0FAAFF' },
      { name: 'Salesforce', color: '#00A1E0' },
      { name: 'ServiceNow', color: '#62D84E' },
      { name: 'Confluence', logo: 'confluence', color: '#172B4D' },
      { name: 'Jira', logo: 'jira', color: '#0052CC' },
      { name: 'Bitbucket', logo: 'bitbucket', color: '#0052CC' },
      { name: 'Drupal', logo: 'drupal', color: '#0678BE' },
    ],
  },
  {
    title: 'Custom Data & Web',
    blurb: 'Structured payloads, feeds and crawlers.',
    connectors: [
      { name: 'CSV', color: '#217346', available: true, kind: 'files' },
      { name: 'JSON', color: '#8A8A8A' },
      { name: 'XML', color: '#F1662A' },
      { name: 'Web Crawler', color: '#2f6dff' },
      { name: 'RSS', logo: 'rss', color: '#FFA500' },
      { name: 'X (Twitter)', logo: 'x', color: '#000000' },
      { name: 'Facebook Workplace', logo: 'facebook', color: '#0866FF' },
      { name: 'Generic', color: '#697079' },
    ],
  },
]
