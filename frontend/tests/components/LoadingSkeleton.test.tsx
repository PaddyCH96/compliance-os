import { describe, it, expect } from 'vitest'
import { render } from '@testing-library/react'
import LoadingSkeleton from '../../components/LoadingSkeleton'

describe('LoadingSkeleton', () => {
  it('renders single skeleton by default', () => {
    const { container } = render(<LoadingSkeleton />)
    const skeletons = container.querySelectorAll('.sk')
    expect(skeletons.length).toBe(1)
  })

  it('renders multiple skeletons when count is specified', () => {
    const { container } = render(<LoadingSkeleton count={5} />)
    const skeletons = container.querySelectorAll('.sk')
    expect(skeletons.length).toBe(5)
  })

  it('applies card variant class', () => {
    const { container } = render(<LoadingSkeleton variant="card" />)
    expect(container.querySelector('.sk-card')).toBeInTheDocument()
  })

  it('applies metric variant class', () => {
    const { container } = render(<LoadingSkeleton variant="metric" />)
    expect(container.querySelector('.sk-metric')).toBeInTheDocument()
  })

  it('applies table-row variant class', () => {
    const { container } = render(<LoadingSkeleton variant="table-row" />)
    expect(container.querySelector('.sk-table-row')).toBeInTheDocument()
  })

  it('applies circle variant class', () => {
    const { container } = render(<LoadingSkeleton variant="circle" />)
    expect(container.querySelector('.sk-circle')).toBeInTheDocument()
  })
})
