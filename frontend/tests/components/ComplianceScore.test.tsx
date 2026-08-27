import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import ComplianceScore from '../../components/ComplianceScore'

describe('ComplianceScore', () => {
  it('renders the score number', () => {
    render(<ComplianceScore score={85} />)
    expect(screen.getByText('85')).toBeInTheDocument()
  })

  it('shows "Good" label for score >= 75', () => {
    render(<ComplianceScore score={85} />)
    expect(screen.getByText(/Good/)).toBeInTheDocument()
  })

  it('shows "Fair" label for score 50-74', () => {
    render(<ComplianceScore score={60} />)
    expect(screen.getByText(/Fair/)).toBeInTheDocument()
  })

  it('shows "At Risk" label for score < 50', () => {
    render(<ComplianceScore score={30} />)
    expect(screen.getByText(/At Risk/)).toBeInTheDocument()
  })

  it('clamps score to 0-100 range', () => {
    render(<ComplianceScore score={150} />)
    expect(screen.getByText('100')).toBeInTheDocument()
  })

  it('clamps negative score to 0', () => {
    render(<ComplianceScore score={-10} />)
    expect(screen.getByText('0')).toBeInTheDocument()
  })
})
