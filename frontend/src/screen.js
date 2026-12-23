// Phone or not (003 research.md §15, §16). Phone: up to 767 px wide; tablet 768-1023 px; PC from
// 1024 px. The SAME phone limit is written once in frontend/src/styles.css
// (`@media (max-width: 767.98px)`): change both together.

import { useEffect, useState } from 'react'

const PHONE_QUERY = '(max-width: 767.98px)'

// true while the window is phone-sized; follows the window when it is resized.
export function useIsPhone() {
  const [isPhone, setIsPhone] = useState(() => window.matchMedia(PHONE_QUERY).matches)

  useEffect(() => {
    const media = window.matchMedia(PHONE_QUERY)
    const update = () => setIsPhone(media.matches)
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])

  return isPhone
}
