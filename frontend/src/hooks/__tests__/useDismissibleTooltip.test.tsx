import { test, expect, vi, beforeEach, afterEach } from 'vitest'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { useDismissibleTooltip } from '../useDismissibleTooltip'

let api: ReturnType<typeof useDismissibleTooltip>

function Harness() {
  api = useDismissibleTooltip()
  return (
    <div>
      <div data-testid="chart" {...api.wrapperProps} />
      <div data-testid="outside" />
    </div>
  )
}

const tapOn = (label: string) => {
  fireEvent.pointerDown(screen.getByTestId('chart'), { pointerType: 'touch' })
  click(label)
}
// The hook reads the label the probe left, a tick after the click.
const click = (label: string) => {
  api.labelRef.current = label
  act(() => {
    api.onChartClick()
    vi.runAllTimers()
  })
}

beforeEach(() => { vi.useFakeTimers() })
afterEach(() => { vi.useRealTimers() })

test('a tap outside the chart closes the tooltip, a tap on the chart opens it again', () => {
  render(<Harness />)
  expect(api.tooltipActive).toBeUndefined()
  fireEvent.pointerDown(screen.getByTestId('outside'))
  expect(api.tooltipActive).toBe(false)
  tapOn('2026-03')
  expect(api.tooltipActive).toBe(true)
})

test('a second tap on the same month closes it, another month moves it', () => {
  render(<Harness />)
  tapOn('2026-03')
  expect(api.tooltipActive).toBe(true)
  tapOn('2026-04')
  expect(api.tooltipActive).toBe(true)
  tapOn('2026-04')
  expect(api.tooltipActive).toBe(false)
  tapOn('2026-04')
  expect(api.tooltipActive).toBe(true)
})

test('scrolling closes it, and a mouse over the chart gives it back to recharts', () => {
  render(<Harness />)
  fireEvent.scroll(document)
  expect(api.tooltipActive).toBe(false)
  fireEvent.pointerMove(screen.getByTestId('chart'), { pointerType: 'mouse' })
  expect(api.tooltipActive).toBeUndefined()
})

test('a mouse click leaves the tooltip alone', () => {
  render(<Harness />)
  fireEvent.pointerDown(screen.getByTestId('chart'), { pointerType: 'mouse' })
  click('2026-03')
  click('2026-03')
  expect(api.tooltipActive).toBeUndefined()
})
