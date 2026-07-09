import {
  siBitbucket,
  siBox,
  siConfluence,
  siDropbox,
  siDrupal,
  siFacebook,
  siGooglebigquery,
  siGoogledrive,
  siJira,
  siMongodb,
  siMysql,
  siPostgresql,
  siRss,
  siSap,
  siSnowflake,
  siX,
} from 'simple-icons'
import { Boxes } from 'lucide-react'

type SI = { hex: string; path: string }

const SI_MAP: Record<string, SI> = {
  postgresql: siPostgresql, mysql: siMysql, mongodb: siMongodb, snowflake: siSnowflake,
  googlebigquery: siGooglebigquery, dropbox: siDropbox, box: siBox, googledrive: siGoogledrive,
  confluence: siConfluence, jira: siJira, bitbucket: siBitbucket, sap: siSap, drupal: siDrupal,
  rss: siRss, x: siX, facebook: siFacebook,
}

// Renders a brand logo (simple-icons, in brand color) or a colored fallback mark.
export function BrandIcon({ logo, color = '#697079', size = 26 }: { logo?: string; color?: string; size?: number }) {
  const icon = logo ? SI_MAP[logo] : undefined
  if (icon) {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill={`#${icon.hex}`} aria-hidden role="img">
        <path d={icon.path} />
      </svg>
    )
  }
  return <Boxes size={size} strokeWidth={1.75} style={{ color }} aria-hidden />
}
