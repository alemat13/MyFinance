import { useCallback, useEffect, useRef, useState } from 'react'
import type { PointerEvent as ReactPointerEvent, RefObject } from 'react'
import { useActiveTooltipLabel } from 'recharts'

// A recharts tooltip opened by a tap stays open on a touch screen: there is no
// mouse leaving the chart to close it (MYF-89). This hook takes it over: a tap
// outside the chart or any scroll closes it, a second tap on the same month
// closes it too, and a mouse moving over the chart gives control back to
// recharts, so the desktop hover behaves as before.
//
// Usage: spread `wrapperProps` on a div around the ResponsiveContainer, pass
// `onChartClick` to the chart's onClick, `tooltipActive` to <Tooltip active>,
// and render <TooltipLabelProbe labelRef={labelRef} /> inside the chart.
export function useDismissibleTooltip() {
  const ref = useRef<HTMLDivElement>(null)
  // undefined: recharts decides (mouse); true/false: a tap opened/closed it.
  const [active, setActive] = useState<boolean | undefined>(undefined)
  // Month (or point) the open tooltip was tapped on, null when none is open.
  const tapped = useRef<string | null>(null)
  const pointerType = useRef<string>('mouse')

  useEffect(() => {
    const hide = () => {
      tapped.current = null
      setActive(false)
    }
    const onPointerDown = (e: PointerEvent) => {
      if (!ref.current?.contains(e.target as Node)) hide()
    }
    document.addEventListener('pointerdown', onPointerDown)
    // Capture: scroll doesn't bubble, and the page may scroll inside a container.
    document.addEventListener('scroll', hide, { capture: true, passive: true })
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('scroll', hide, { capture: true })
    }
  }, [])

  const onPointerDown = useCallback((e: ReactPointerEvent) => {
    pointerType.current = e.pointerType
  }, [])
  const onPointerMove = useCallback((e: ReactPointerEvent) => {
    if (e.pointerType === 'mouse') setActive(undefined)
  }, [])

  // The label the chart's onClick hands over is the one from before the tap
  // (recharts updates it after the click on a touch screen), so the decision
  // waits a tick and reads the chart's own active label through the probe.
  const labelRef = useRef<string | null>(null)
  const onChartClick = useCallback(() => {
    if (pointerType.current === 'mouse') return
    setTimeout(() => {
      const label = labelRef.current
      if (label != null && label === tapped.current) {
        tapped.current = null
        setActive(false)
      } else {
        tapped.current = label
        setActive(true)
      }
    }, 0)
  }, [])

  return {
    wrapperProps: { ref, onPointerDown, onPointerMove },
    onChartClick,
    labelRef,
    tooltipActive: active,
  }
}

/** Renders nothing: keeps `labelRef` on the chart's active tooltip label. */
export function TooltipLabelProbe({ labelRef }: { labelRef: RefObject<string | null> }) {
  const label = useActiveTooltipLabel()
  useEffect(() => {
    labelRef.current = label == null ? null : String(label)
  }, [label, labelRef])
  return null
}
