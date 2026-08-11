import { useOutletContext } from 'react-router-dom'
import { ProductPlayground } from '../lake/ProductPlayground'

/**
 * Ask this product a question **as a named consumer**.
 *
 * Asking as yourself is not offered, and that is not a limitation to work
 * around: a run is recorded against a grant, and a grant belongs to a consumer.
 * An answer produced under nobody's grant proves nothing about what a consumer
 * would actually receive — different masking, different scope, different
 * answer — so the platform declines to produce one.
 */
export function ProductPlaygroundTab() {
  const { productId } = useOutletContext<any>()
  return <ProductPlayground productId={productId} />
}
