import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import Sidebar from '../../components/Sidebar'

describe('Sidebar', () => {
  it('renders all navigation items', () => {
    render(<Sidebar activeTab="dashboard" onTabChange={vi.fn()} />)
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Documents')).toBeInTheDocument()
    expect(screen.getByText('Transactions')).toBeInTheDocument()
    expect(screen.getByText('Anomalies')).toBeInTheDocument()
    expect(screen.getByText('Reconciliation')).toBeInTheDocument()
    expect(screen.getByText('Reports')).toBeInTheDocument()
    expect(screen.getByText('Settings')).toBeInTheDocument()
  })

  it('calls onTabChange when clicked', () => {
    const onTabChange = vi.fn()
    render(<Sidebar activeTab="dashboard" onTabChange={onTabChange} />)
    fireEvent.click(screen.getByText('Documents'))
    expect(onTabChange).toHaveBeenCalledWith('documents')
  })

  it('highlights active tab', () => {
    render(<Sidebar activeTab="documents" onTabChange={vi.fn()} />)
    const docsButton = screen.getByText('Documents').closest('button')
    expect(docsButton).toHaveClass('active')
  })

  it('renders brand name', () => {
    render(<Sidebar activeTab="dashboard" onTabChange={vi.fn()} />)
    expect(screen.getByText('ComplianceOS')).toBeInTheDocument()
  })

  it('renders user info', () => {
    render(<Sidebar activeTab="dashboard" onTabChange={vi.fn()} />)
    expect(screen.getByText('Admin Corp')).toBeInTheDocument()
  })
})
