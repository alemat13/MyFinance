import { describe, test, expect, vi, beforeEach, afterEach, onTestFinished } from 'vitest'
import { screen, fireEvent, waitFor, within } from '@testing-library/react'
import { renderWithProviders } from '../../test-utils'
import TransactionsPage from '../TransactionsPage'
import { formatDateGroupHeader } from '../../utils/transactions'

const { mockSearchTransactions, mockFetchAccounts, mockFetchCategories, mockCreateTransaction, mockUpdateTransaction, mockDeleteTransaction, mockFetchUsers, mockFetchSplitWeights, mockFetchTransaction, mockFetchTransactionHistory, mockBulkUpdateTransactions, mockBulkDeleteTransactions, mockBulkDeleteTransactionsByFilter, mockFetchDivideSiblings } = vi.hoisted(() => ({
  mockSearchTransactions: vi.fn(),
  mockFetchAccounts: vi.fn(),
  mockFetchCategories: vi.fn(),
  mockCreateTransaction: vi.fn(),
  mockUpdateTransaction: vi.fn(),
  mockDeleteTransaction: vi.fn(),
  mockFetchUsers: vi.fn().mockResolvedValue([]),
  mockFetchSplitWeights: vi.fn().mockResolvedValue([]),
  mockFetchTransaction: vi.fn(),
  mockFetchTransactionHistory: vi.fn().mockResolvedValue([]),
  mockBulkUpdateTransactions: vi.fn(),
  mockBulkDeleteTransactions: vi.fn(),
  mockBulkDeleteTransactionsByFilter: vi.fn(),
  mockFetchDivideSiblings: vi.fn().mockResolvedValue([]),
}))
const mockFetchTags = vi.hoisted(() => vi.fn().mockResolvedValue([]))
const mockCreateTransactionLink = vi.hoisted(() => vi.fn())

vi.mock('../../api/client', () => ({
  fetchPendingTransactions: () => Promise.resolve([]),
  searchTransactions: mockSearchTransactions,
  fetchAccounts: mockFetchAccounts,
  fetchCategories: mockFetchCategories,
  createTransaction: mockCreateTransaction,
  updateTransaction: mockUpdateTransaction,
  deleteTransaction: mockDeleteTransaction,
  fetchUsers: mockFetchUsers,
  fetchSplitWeights: mockFetchSplitWeights,
  fetchTransaction: mockFetchTransaction,
  fetchTransactionHistory: mockFetchTransactionHistory,
  bulkUpdateTransactions: mockBulkUpdateTransactions,
  bulkDeleteTransactions: mockBulkDeleteTransactions,
  bulkDeleteTransactionsByFilter: mockBulkDeleteTransactionsByFilter,
  fetchDivideSiblings: mockFetchDivideSiblings,
  fetchTags: mockFetchTags,
  suggestCategories: mockSuggestCategories,
  applyCategorizerSuggestions: mockApplyCategorizerSuggestions,
  fetchSavedFilters: mockFetchSavedFilters,
  createSavedFilter: mockCreateSavedFilter,
  updateSavedFilter: mockUpdateSavedFilter,
  deleteSavedFilter: mockDeleteSavedFilter,
  reorderSavedFilters: mockReorderSavedFilters,
  createTransactionLink: mockCreateTransactionLink,
}))

const { mockFetchSavedFilters, mockCreateSavedFilter, mockUpdateSavedFilter, mockDeleteSavedFilter, mockReorderSavedFilters } = vi.hoisted(() => ({
  mockFetchSavedFilters: vi.fn().mockResolvedValue([]),
  mockCreateSavedFilter: vi.fn(),
  mockUpdateSavedFilter: vi.fn(),
  mockDeleteSavedFilter: vi.fn(),
  mockReorderSavedFilters: vi.fn(),
}))

const { mockSuggestCategories, mockApplyCategorizerSuggestions } = vi.hoisted(() => ({
  mockSuggestCategories: vi.fn(),
  mockApplyCategorizerSuggestions: vi.fn(),
}))

const { mockDownloadBlob } = vi.hoisted(() => ({
  mockDownloadBlob: vi.fn(),
}))

vi.mock('../../utils/download', () => ({
  downloadBlob: mockDownloadBlob,
}))

const baseAccount = { id: 1, name: 'Checking', type: 'Checking', balance: 100, currency: 'USD', created_at: '2026-01-01', users: [], split_weights: [] }
const baseCategory = { id: 1, name: 'Salary', type: 'Income', splits: [] }

const searchResult = (items: any[]) => ({ items, total: items.length, page: 1, page_size: 50, total_pages: 1 })

beforeEach(() => {
  vi.clearAllMocks()
  mockFetchUsers.mockResolvedValue([])
  mockFetchSplitWeights.mockResolvedValue([])
  mockFetchTransactionHistory.mockResolvedValue([])
  mockFetchDivideSiblings.mockResolvedValue([])
  mockFetchSavedFilters.mockResolvedValue([])
  mockFetchTags.mockResolvedValue([])
  window.history.replaceState(null, '', '/')
  localStorage.removeItem('transactionsSortDir')
})

afterEach(() => {
  window.history.replaceState(null, '', '/')
})

test('shows loading state', () => {
  mockSearchTransactions.mockReturnValue(new Promise(() => {}))
  mockFetchAccounts.mockReturnValue(new Promise(() => {}))
  mockFetchCategories.mockReturnValue(new Promise(() => {}))

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  expect(screen.getByText('Loading...')).toBeInTheDocument()
})

test('renders transactions with account/category dropdowns', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([{ id: 1, date: '2026-01-15', payee: 'Test', memo: null, amount: 50, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', splits: [] }]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('Test')).toBeInTheDocument()
  })
})

test('groups same-day transactions under one date header, sorted by date by default', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([
    { id: 1, date: '2026-01-15', payee: 'Coffee', memo: null, amount: -5, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', splits: [] },
    { id: 2, date: '2026-01-15', payee: 'Lunch', memo: null, amount: -12, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', splits: [] },
    { id: 3, date: '2026-01-14', payee: 'Groceries', memo: null, amount: -30, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', splits: [] },
  ]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('Coffee')).toBeInTheDocument()
  })

  expect(screen.getAllByText(formatDateGroupHeader('2026-01-15'))).toHaveLength(1)
  expect(screen.getAllByText(formatDateGroupHeader('2026-01-14'))).toHaveLength(1)
})

test('a failed search shows its error above the list and keeps the filter bar', async () => {
  mockSearchTransactions.mockRejectedValue(new Error('Failed to load'))
  mockFetchAccounts.mockResolvedValue([])
  mockFetchCategories.mockResolvedValue([])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByRole('alert')).toHaveTextContent('Failed to load')
  })
  // The filter is still there to change or clear.
  expect(screen.getByRole('button', { name: 'Simple' })).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Advanced' })).toBeInTheDocument()
})

test('clicking + New Transaction opens the detail panel in create mode', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([])
  mockFetchCategories.mockResolvedValue([])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('No transactions match your filters')).toBeInTheDocument()
  })

  fireEvent.click(screen.getByText('+ New Transaction'))

  expect(screen.getByRole('dialog', { name: 'New Transaction' })).toBeInTheDocument()
  expect(screen.getByPlaceholderText('Payee')).toBeInTheDocument()
  expect(screen.queryByText('Delete')).not.toBeInTheDocument()
  expect(mockFetchTransaction).not.toHaveBeenCalled()
})

test('clicking a transaction row opens the detail view and updates the URL', async () => {
  const txn = { id: 1, date: '2026-01-15', payee: 'Test', memo: null, amount: 50, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD', splits: [] }
  mockSearchTransactions.mockResolvedValue(searchResult([txn]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchTransaction.mockResolvedValue(txn)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('Test')).toBeInTheDocument()
  })

  fireEvent.click(screen.getByText('Test'))

  await waitFor(() => {
    expect(mockFetchTransaction).toHaveBeenCalledWith(1, null)
  })
  expect(window.location.search).toContain('transaction=1')
  expect(await screen.findByRole('dialog')).toBeInTheDocument()
})

test('saving from the detail view refreshes the transaction list without refetching accounts/categories/users', async () => {
  const txn = {
    id: 1, date: '2026-01-15', payee: 'Test', memo: null, amount: 50, account_id: 1, account_name: 'Checking',
    category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD',
    splits: [{ user_id: 1, user_name: 'Alex', weight: 1, share_amount: 50, source: 'custom' }],
  }
  mockSearchTransactions.mockResolvedValue(searchResult([txn]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchTransaction.mockResolvedValue(txn)
  mockUpdateTransaction.mockResolvedValue({ ...txn, payee: 'Updated' })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('Test')).toBeInTheDocument()
  })
  fireEvent.click(screen.getByText('Test'))
  await screen.findByRole('dialog')

  mockFetchAccounts.mockClear()
  mockFetchCategories.mockClear()
  mockFetchUsers.mockClear()
  mockSearchTransactions.mockClear()

  fireEvent.click(screen.getByText('Save'))

  await waitFor(() => {
    expect(mockUpdateTransaction).toHaveBeenCalled()
  })
  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalled()
  })
  expect(mockFetchAccounts).not.toHaveBeenCalled()
  expect(mockFetchCategories).not.toHaveBeenCalled()
  expect(mockFetchUsers).not.toHaveBeenCalled()
})

test('pressing Enter on a focused transaction row opens the detail view', async () => {
  const txn = { id: 1, date: '2026-01-15', payee: 'Test', memo: null, amount: 50, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD', splits: [] }
  mockSearchTransactions.mockResolvedValue(searchResult([txn]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchTransaction.mockResolvedValue(txn)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(screen.getByText('Test')).toBeInTheDocument()
  })

  const row = screen.getByText('Test').closest('tr')!
  expect(row).toHaveAttribute('tabIndex', '0')
  fireEvent.keyDown(row, { key: 'Enter' })

  await waitFor(() => {
    expect(mockFetchTransaction).toHaveBeenCalledWith(1, null)
  })
  expect(await screen.findByRole('dialog')).toBeInTheDocument()
})

test('simple mode text search triggers a debounced search request', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())
  mockSearchTransactions.mockClear()

  fireEvent.change(screen.getByPlaceholderText('Search payee/memo'), { target: { value: 'amazon' } })

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ search: 'amazon' }))
  }, { timeout: 1000 })
})

test('advanced mode builds a conditions request', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())

  fireEvent.click(screen.getByText('Advanced'))
  fireEvent.click(screen.getByText('+ Add condition'))

  const valueInput = screen.getByRole('textbox') // payee value input, default field
  fireEvent.change(valueInput, { target: { value: 'amazon' } })

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({
      match_mode: 'all',
      conditions: [{ field: 'payee', operator: 'contains', value: 'amazon', value2: undefined }],
    }))
  }, { timeout: 1000 })
})

test('pagination controls change page', async () => {
  mockSearchTransactions.mockResolvedValue({ items: [], total: 60, page: 1, page_size: 50, total_pages: 2 })
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Page 1 / 2')).toBeInTheDocument())

  fireEvent.click(screen.getByText('Next'))

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ page: 2 }))
  })
})

test('the date order toggle flips newest/oldest first, and a new visit opens newest first', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  const { unmount } = renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ sort_by: 'date', sort_dir: 'desc' }))
  })

  fireEvent.click(screen.getByRole('button', { name: /Newest first/ }))

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({ sort_dir: 'asc', page: 1 }))
  })
  expect(screen.getByRole('button', { name: /Oldest first/ })).toBeInTheDocument()
  expect(window.location.search).toContain('sort_dir=asc')
  expect(localStorage.getItem('transactionsSortDir')).toBeNull()

  // A later visit without the URL parameter opens newest first, even with an
  // order left in storage by an older version.
  unmount()
  window.history.replaceState(null, '', '/')
  localStorage.setItem('transactionsSortDir', 'asc')
  mockSearchTransactions.mockClear()
  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ sort_dir: 'desc' }))
  })
  expect(screen.getByRole('button', { name: /Newest first/ })).toBeInTheDocument()
  expect(localStorage.getItem('transactionsSortDir')).toBeNull()
})

test('hydrates simple-mode filters from the URL on mount', async () => {
  window.history.replaceState(null, '', '/?q=amazon&page=2')
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ search: 'amazon', page: 2 }))
  })
  expect(screen.getByPlaceholderText('Search payee/memo')).toHaveValue('amazon')
})

test('changing a simple-mode filter updates the URL', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())

  fireEvent.change(screen.getByPlaceholderText('Search payee/memo'), { target: { value: 'amazon' } })

  await waitFor(() => {
    expect(window.location.search).toContain('q=amazon')
  }, { timeout: 1000 })
})

test('advanced mode conditions round-trip through the conditions URL param', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())

  fireEvent.click(screen.getByText('Advanced'))
  fireEvent.click(screen.getByText('+ Add condition'))
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'amazon' } })

  await waitFor(() => {
    expect(window.location.search).toContain('mode=advanced')
    expect(window.location.search).toContain('conditions=')
  }, { timeout: 1000 })

  const conditionsParam = new URLSearchParams(window.location.search).get('conditions')!
  expect(JSON.parse(decodeURIComponent(conditionsParam))).toEqual([
    { field: 'payee', operator: 'contains', value: 'amazon', value2: '' },
  ])
})

test('changing the Reconciled filter sends it in the search request and updates the URL', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())

  fireEvent.change(screen.getByText('Reconciled: any').closest('select')!, { target: { value: 'false' } })

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ reconciled: false }))
    expect(window.location.search).toContain('reconciled=false')
  })
})

const twoTxns = [
  { id: 1, date: '2026-01-15', payee: 'Coffee', memo: null, amount: -5, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD', splits: [] },
  { id: 2, date: '2026-01-14', payee: 'Lunch', memo: null, amount: -12, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD', splits: [] },
]

test('selecting rows shows the bulk-actions bar with correct count, and Clear selection empties it', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()

  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))

  expect(screen.getByText('1 selected')).toBeInTheDocument()
  expect(screen.getByText('Bulk Edit')).toBeInTheDocument()

  fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
  expect(screen.getByText('2 selected')).toBeInTheDocument()

  fireEvent.click(screen.getByText('Clear selection'))
  expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()
})

test('select-all-on-page checkbox selects and deselects every row currently shown', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select all on this page'))
  expect(screen.getByText('2 selected')).toBeInTheDocument()

  fireEvent.click(screen.getByLabelText('Select all on this page'))
  expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()
})

test('clicking a row checkbox does not open the transaction detail modal', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(mockFetchTransaction).not.toHaveBeenCalled()
})

test('clicking the reconciled icon toggles it without opening the transaction detail modal', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], reconciled: true })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Mark Coffee as reconciled'))

  await waitFor(() => {
    expect(mockUpdateTransaction).toHaveBeenCalledWith(1, { reconciled: true }, null)
  })
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(mockFetchTransaction).not.toHaveBeenCalled()
})

test('toggling the reconciled icon updates the row in place without a full list reload', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], reconciled: true })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
  mockSearchTransactions.mockClear()

  fireEvent.click(screen.getByLabelText('Mark Coffee as reconciled'))

  await waitFor(() => {
    expect(screen.getByLabelText('Mark Coffee as unreconciled')).toBeInTheDocument()
  })
  expect(mockSearchTransactions).not.toHaveBeenCalled()
})

test('toggling the reconciled icon preserves the current row selection', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], reconciled: true })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
  expect(screen.getByText('1 selected')).toBeInTheDocument()

  fireEvent.click(screen.getByLabelText('Mark Coffee as reconciled'))

  await waitFor(() => {
    expect(screen.getByLabelText('Mark Coffee as unreconciled')).toBeInTheDocument()
  })
  expect(screen.getByText('1 selected')).toBeInTheDocument()
  expect(screen.getByLabelText('Select transaction Lunch')).toBeChecked()
})

test('reverts the reconciled icon and reloads if the toggle PATCH fails', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockUpdateTransaction.mockRejectedValue(new Error('Update failed'))

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
  mockSearchTransactions.mockClear()
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))

  fireEvent.click(screen.getByLabelText('Mark Coffee as reconciled'))

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalled()
  })
  await waitFor(() => {
    expect(screen.getByLabelText('Mark Coffee as reconciled')).toBeInTheDocument()
  })
})

test('toggling a row to match the opposite of the active Reconciled filter removes it from view', async () => {
  window.history.replaceState(null, '', '/?reconciled=false')
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], reconciled: true })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
  expect(screen.getByText('2 results')).toBeInTheDocument()
  mockSearchTransactions.mockClear()

  fireEvent.click(screen.getByLabelText('Mark Coffee as reconciled'))

  await waitFor(() => {
    expect(screen.queryByText('Coffee')).not.toBeInTheDocument()
  })
  expect(screen.getByText('1 result')).toBeInTheDocument()
  expect(mockSearchTransactions).not.toHaveBeenCalled()
})

test('clicking Bulk Edit with N selected opens BulkEditModal with the right transaction ids', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
  fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
  fireEvent.click(screen.getByText('Bulk Edit'))

  expect(screen.getByRole('dialog', { name: 'Bulk Edit Transactions' })).toBeInTheDocument()
  expect(screen.getByText('2 transactions selected')).toBeInTheDocument()
})

test('with the whole page selected, Bulk Edit offers every transaction the filter matches', async () => {
  mockSearchTransactions.mockResolvedValue({ ...searchResult(twoTxns), total: 120, total_pages: 3 })
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
  fireEvent.click(screen.getByText('Bulk Edit'))
  // Only part of the page ticked: no offer to extend.
  expect(screen.queryByText('Select all 120 transactions')).not.toBeInTheDocument()
  fireEvent.click(screen.getByText('Cancel'))

  fireEvent.click(screen.getByLabelText('Select all on this page'))
  fireEvent.click(screen.getByText('Bulk Edit'))
  expect(screen.getByText('Select all 120 transactions')).toBeInTheDocument()
})

test('clicking Categorize asks the model about exactly the selected transactions', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockSuggestCategories.mockResolvedValue({
    model_id: 1, threshold: 0.8, items: [], category_changes: 0, high_confidence_changes: 0,
  })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
  fireEvent.click(screen.getByText('Categorize'))

  expect(screen.getByRole('dialog', { name: 'Categorize automatically' })).toBeInTheDocument()
  await waitFor(() => expect(mockSuggestCategories).toHaveBeenCalledWith([2]))
})


test('outside admin mode there is no Delete selected button', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
  expect(screen.getByText('Bulk Edit')).toBeInTheDocument()
  expect(screen.queryByText('Delete selected')).not.toBeInTheDocument()
})

describe('admin mode', () => {
  beforeEach(() => { window.history.replaceState(null, '', '/?view=transactions&admin') })
  afterEach(() => { window.history.replaceState(null, '', '/') })

  test('clicking Delete selected opens a confirm dialog, and Cancel does not call the API', async () => {
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
    fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
    fireEvent.click(screen.getByText('Delete selected'))

    expect(screen.getByRole('dialog', { name: 'Delete transactions' })).toBeInTheDocument()
    expect(screen.getByText('Delete 2 transactions')).toBeInTheDocument()

    fireEvent.click(screen.getByText('Cancel'))

    expect(mockBulkDeleteTransactions).not.toHaveBeenCalled()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.getByText('2 selected')).toBeInTheDocument()
  })

  test('confirming bulk delete calls bulkDeleteTransactions with selected ids, reloads, and clears selection', async () => {
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])
    mockBulkDeleteTransactions.mockResolvedValue({ deleted_count: 2, transaction_ids: [1, 2] })

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
    fireEvent.click(screen.getByLabelText('Select transaction Lunch'))
    fireEvent.click(screen.getByText('Delete selected'))
    mockSearchTransactions.mockResolvedValue(searchResult([]))

    fireEvent.click(screen.getByText('Delete 2 transactions'))

    await waitFor(() => {
      expect(mockBulkDeleteTransactions).toHaveBeenCalledWith([1, 2], null)
    })
    await waitFor(() => {
      expect(mockSearchTransactions).toHaveBeenCalledTimes(2)
    })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()
  })

  test('with the whole page ticked, delete can extend to every matching transaction', async () => {
    mockSearchTransactions.mockResolvedValue({ items: twoTxns, total: 60, page: 1, page_size: 50, total_pages: 2 })
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])
    mockBulkDeleteTransactionsByFilter.mockResolvedValue({ deleted_count: 60, transaction_ids: [] })

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
    fireEvent.click(screen.getByLabelText('Select all on this page'))
    fireEvent.click(screen.getByText('Delete selected'))
    fireEvent.click(screen.getByText('Select all 60 transactions'))
    fireEvent.click(screen.getByText('Delete 60 transactions'))

    await waitFor(() => {
      expect(mockBulkDeleteTransactionsByFilter).toHaveBeenCalledWith(expect.objectContaining({ page: 1 }), 60, null)
    })
    expect(mockBulkDeleteTransactions).not.toHaveBeenCalled()
  })

  test('shows an error toast and leaves the selection unchanged if bulk delete fails', async () => {
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])
    mockBulkDeleteTransactions.mockRejectedValue(new Error('Delete failed'))

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
    fireEvent.click(screen.getByText('Delete selected'))
    fireEvent.click(screen.getByText('Delete 1 transaction'))

    await waitFor(() => {
      expect(screen.getByText('Delete failed')).toBeInTheDocument()
    })
    expect(screen.getByText('1 selected')).toBeInTheDocument()
  })
})

test('changing page clears the existing selection', async () => {
  mockSearchTransactions.mockResolvedValue({ items: twoTxns, total: 60, page: 1, page_size: 50, total_pages: 2 })
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
  expect(screen.getByText('1 selected')).toBeInTheDocument()

  mockSearchTransactions.mockResolvedValue({ items: [], total: 60, page: 2, page_size: 50, total_pages: 2 })
  fireEvent.click(screen.getByText('Next'))

  await waitFor(() => expect(screen.getByText('Page 2 / 2')).toBeInTheDocument())
  expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()
})

const jointAccount = {
  id: 1, name: 'Joint', type: 'Checking', balance: 100, currency: 'USD', created_at: '2026-01-01',
  users: [{ user_id: 1, user_name: 'Bob', ownership_percentage: 50 }, { user_id: 2, user_name: 'Alice', ownership_percentage: 50 }],
  split_weights: [],
}

const personalAccount = {
  id: 2, name: 'Bob Personal', type: 'Checking', balance: 100, currency: 'USD', created_at: '2026-01-01',
  users: [{ user_id: 1, user_name: 'Bob', ownership_percentage: 100 }],
  split_weights: [],
}

const groceryOnJoint = {
  id: 1, date: '2026-01-15', payee: 'Grocery', memo: null, amount: -100, account_id: 1, account_name: 'Joint',
  category_id: 1, category_name: 'Salary', accounting_month_offset: 0, accounting_month: '2026-01', reconciled: false, currency: 'USD',
  splits: [{ user_id: 1, user_name: 'Bob', weight: 55, share_amount: -55, source: 'custom' }, { user_id: 2, user_name: 'Alice', weight: 45, share_amount: -45, source: 'custom' }],
}

const groceryOnPersonal = {
  ...groceryOnJoint, id: 2, account_id: 2, account_name: 'Bob Personal',
}

test('shows My share and Balance columns for a jointly-owned account, computed from ownership and split share', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  expect(screen.getByText('My share')).toBeInTheDocument()
  expect(screen.getByText('Balance')).toBeInTheDocument()
  const row = screen.getByText('Grocery').closest('tr')!
  expect(within(row).getByText('-$55.00', { selector: 'td' })).toBeInTheDocument()
  expect(within(row).getByText('-$5.00', { selector: 'td' })).toBeInTheDocument()
})

test('Balance is positive when the user paid a shared expense from their own fully-owned account', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnPersonal]))
  mockFetchAccounts.mockResolvedValue([personalAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  const row = screen.getByText('Grocery').closest('tr')!
  expect(within(row).getByText('-$55.00', { selector: 'td' })).toBeInTheDocument()
  expect(within(row).getByText('$45.00', { selector: 'td' })).toBeInTheDocument()
})

test('hides My share and Balance columns when no specific user is selected', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  expect(screen.queryByText('My share')).not.toBeInTheDocument()
  expect(screen.queryByText('Balance')).not.toBeInTheDocument()
})

test('Total row sums Amount, My share, and Balance across the displayed rows', async () => {
  const txnA = { ...groceryOnJoint, id: 1, payee: 'Grocery', amount: -100, splits: [{ user_id: 1, user_name: 'Bob', weight: 60, share_amount: -60, source: 'custom' }, { user_id: 2, user_name: 'Alice', weight: 40, share_amount: -40, source: 'custom' }] }
  const txnB = { ...groceryOnJoint, id: 2, payee: 'Rent', amount: -50, splits: [{ user_id: 1, user_name: 'Bob', weight: 40, share_amount: -20, source: 'custom' }, { user_id: 2, user_name: 'Alice', weight: 60, share_amount: -30, source: 'custom' }] }
  mockSearchTransactions.mockResolvedValue(searchResult([txnA, txnB]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Rent')).toBeInTheDocument())

  const totalRow = screen.getByText('Total').closest('tr')!
  expect(within(totalRow).getByText('-$150.00')).toBeInTheDocument()
  expect(within(totalRow).getByText('-$80.00')).toBeInTheDocument()
  expect(within(totalRow).getByText('-$5.00')).toBeInTheDocument()
})

const bobAndAlice = [
  { id: 1, name: 'Bob', email: null, created_at: '2026-01-01' },
  { id: 2, name: 'Alice', email: null, created_at: '2026-01-01' },
]

test('Export CSV re-requests the current filtered view unpaginated', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchUsers.mockResolvedValue(bobAndAlice)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  mockSearchTransactions.mockClear()
  fireEvent.click(screen.getByText('Export'))
  fireEvent.click(screen.getByText('CSV'))

  await waitFor(() => {
    expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ unpaginated: true, user_id: 1 }))
  })
})

test('downloads a CSV with one Weight/Share/Balance column per household user', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([{
    ...groceryOnJoint, tags: [{ id: 1, name: 'Trip' }, { id: 2, name: 'Work' }],
  }]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchUsers.mockResolvedValue(bobAndAlice)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  fireEvent.click(screen.getByText('Export'))
  fireEvent.click(screen.getByText('CSV'))

  await waitFor(() => expect(mockDownloadBlob).toHaveBeenCalled())
  const [blob, filename] = mockDownloadBlob.mock.calls[0]
  expect(filename).toMatch(/^myfinance-transactions-.*\.csv$/)

  const text: string = await blob.text()
  expect(text).toContain(
    'ID,Date,Payee,Memo,Amount,Currency,Account,Category,Accounting Month,Reconciled,Divide Group ID,Tags,Checkpoint Value,'
    + 'Weight Bob,Weight Alice,Share Bob,Share Alice,Balance Bob,Balance Alice',
  )
  expect(text).toContain('1,2026-01-15,Grocery,,-100,USD,Joint,Salary,2026-01,No,,"Trip, Work",,55,45,-55,-45,-5,5')
})

test('downloads an Excel file with the same data as the CSV export', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchUsers.mockResolvedValue(bobAndAlice)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  fireEvent.click(screen.getByText('Export'))
  fireEvent.click(screen.getByText('Excel'))

  await waitFor(() => expect(mockDownloadBlob).toHaveBeenCalled())
  const [blob, filename] = mockDownloadBlob.mock.calls[0]
  expect(filename).toMatch(/^myfinance-transactions-.*\.xlsx$/)
  expect(blob.type).toBe('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

  const { readSheet } = await import('read-excel-file/universal')
  const rows = await readSheet(blob)

  expect(rows[0]).toEqual([
    'ID', 'Date', 'Payee', 'Memo', 'Amount', 'Currency', 'Account', 'Category',
    'Accounting Month', 'Reconciled', 'Divide Group ID', 'Tags', 'Checkpoint Value',
    'Weight Bob', 'Weight Alice', 'Share Bob', 'Share Alice', 'Balance Bob', 'Balance Alice',
  ])
  expect(rows[1][0]).toBe(1)
  expect(typeof rows[1][0]).toBe('number')
  expect(rows[1][4]).toBe(-100)
})

test('shows an error toast when the export request fails', async () => {
  mockSearchTransactions.mockResolvedValueOnce(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchUsers.mockResolvedValue(bobAndAlice)

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  mockSearchTransactions.mockRejectedValueOnce(new Error('export exploded'))
  fireEvent.click(screen.getByText('Export'))
  fireEvent.click(screen.getByText('CSV'))

  await waitFor(() => {
    expect(screen.getByText('export exploded')).toBeInTheDocument()
  })
  expect(mockDownloadBlob).not.toHaveBeenCalled()
})

test('renders a card list instead of a table below the mobile breakpoint', async () => {
  const originalMatchMedia = window.matchMedia
  window.matchMedia = ((query: string) => ({
    matches: query === '(max-width: 767px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  })) as unknown as typeof window.matchMedia

  try {
    mockSearchTransactions.mockResolvedValue(searchResult([
      { id: 1, date: '2026-01-15', payee: 'Coffee', memo: null, amount: -5, account_id: 1, account_name: 'Checking', category_id: 1, category_name: 'Salary', splits: [] },
    ]))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  } finally {
    window.matchMedia = originalMatchMedia
  }
})

test('the mobile selection bar offers select-all-on-page', async () => {
  const originalMatchMedia = window.matchMedia
  window.matchMedia = ((query: string) => ({
    matches: query === '(max-width: 767px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  })) as unknown as typeof window.matchMedia

  try {
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory])

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
    expect(screen.queryByRole('table')).not.toBeInTheDocument()

    // Nothing selected yet: the bar, and with it select-all, stays out of the way.
    expect(screen.queryByLabelText('Select all on this page')).not.toBeInTheDocument()

    fireEvent.click(screen.getByLabelText('Select transaction Coffee'))
    expect(screen.getByText('1 selected')).toBeInTheDocument()

    fireEvent.click(screen.getByLabelText('Select all on this page'))
    expect(screen.getByText('2 selected')).toBeInTheDocument()
    // Everything on the page is selected, so there's nothing left to extend to.
    expect(screen.queryByLabelText('Select all on this page')).not.toBeInTheDocument()

    fireEvent.click(screen.getByText('Clear selection'))
    expect(screen.queryByText('Bulk Edit')).not.toBeInTheDocument()
  } finally {
    window.matchMedia = originalMatchMedia
  }
})

test('Create rule hands the simple filters over as rule conditions', async () => {
  window.history.replaceState(null, '', '/?q=netflix&account_id=1&amount_max=-5')
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  const onCreateRule = vi.fn()

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} onCreateRule={onCreateRule} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Create rule' }))

  expect(onCreateRule).toHaveBeenCalledWith({
    match_mode: 'all',
    conditions: [
      { field: 'payee', operator: 'contains', value: 'netflix' },
      { field: 'account_id', operator: 'in', value: [1] },
      { field: 'amount', operator: 'lte', value: -5 },
    ],
  })
})

test('the simple filter sends several accounts and categories from the URL', async () => {
  window.history.replaceState(null, '', '/?account_id=1,2&category_id=-1,4')
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenCalled())
  expect(mockSearchTransactions.mock.calls[mockSearchTransactions.mock.calls.length - 1][0]).toMatchObject({
    account_ids: [1, 2], category_ids: [4], uncategorized: true,
  })
})

test('Create rule is disabled until a filter is set', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} onCreateRule={() => {}} />)
  expect(await screen.findByRole('button', { name: 'Create rule' })).toBeDisabled()
})

// ── Saved filters ────────────────────────────────────────────────

const savedFilter = (id: number, name: string, overrides: any = {}) => ({
  id, name, position: id, created_at: '', updated_at: '', mode: 'simple',
  filters: { search: name.toLowerCase(), date_from: '', date_to: '', account_id: 0, category_id: 0,
             amount_min: '', amount_max: '', reconciled: '', sort_dir: 'desc' },
  ...overrides,
})

const renderPage = () => {
  mockSearchTransactions.mockResolvedValue(searchResult([]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
}

test('a saved filter is a button that puts its filter back', async () => {
  mockFetchSavedFilters.mockResolvedValue([
    savedFilter(1, 'Carrefour'),
    savedFilter(2, 'Phone', { mode: 'advanced', filters: { match_mode: 'any', conditions: [
      { field: 'payee', operator: 'contains', value: 'sfr', value2: '' }] } }),
  ])
  renderPage()
  fireEvent.click(await screen.findByRole('button', { name: 'Carrefour' }))
  expect(screen.getByPlaceholderText('Search payee/memo')).toHaveValue('carrefour')
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(
    expect.objectContaining({ search: 'carrefour' })))
  // The active one can be renamed or deleted, and is not saved twice.
  expect(screen.getByRole('button', { name: 'Rename Carrefour' })).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Save filter' })).toBeDisabled()

  fireEvent.click(screen.getByRole('button', { name: 'Phone' }))
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({
    match_mode: 'any', conditions: [expect.objectContaining({ field: 'payee', value: 'sfr' })] })))
  expect(screen.getByRole('button', { name: 'Delete Phone' })).toBeInTheDocument()
})

test('Save filter stores the current filter under a name', async () => {
  mockCreateSavedFilter.mockImplementation(async (data: any) => ({ ...data, id: 7, position: 0, created_at: '', updated_at: '' }))
  renderPage()
  const save = await screen.findByRole('button', { name: 'Save filter' })
  expect(save).toBeDisabled()
  fireEvent.change(screen.getByPlaceholderText('Search payee/memo'), { target: { value: 'carrefour' } })
  fireEvent.click(save)
  fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Courses' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(mockCreateSavedFilter).toHaveBeenCalledWith({
    name: 'Courses', mode: 'simple',
    filters: { search: 'carrefour', date_from: '', date_to: '', account_id: 0, category_id: 0,
               amount_min: '', amount_max: '', reconciled: '', sort_dir: 'desc' },
  }))
  expect(await screen.findByRole('button', { name: 'Courses' })).toBeInTheDocument()
})

test('saving under an existing name replaces that filter', async () => {
  mockFetchSavedFilters.mockResolvedValue([savedFilter(3, 'Courses')])
  mockUpdateSavedFilter.mockImplementation(async (id: number, data: any) => ({ ...savedFilter(id, 'Courses'), ...data }))
  renderPage()
  await screen.findByRole('button', { name: 'Courses' })
  fireEvent.change(screen.getByPlaceholderText('Search payee/memo'), { target: { value: 'lidl' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save filter' }))
  fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'courses' } })
  fireEvent.click(screen.getByRole('button', { name: 'Replace' }))
  await waitFor(() => expect(mockUpdateSavedFilter).toHaveBeenCalledWith(3, expect.objectContaining({
    mode: 'simple', filters: expect.objectContaining({ search: 'lidl' }) })))
  expect(mockCreateSavedFilter).not.toHaveBeenCalled()
})

test('rename and delete the active saved filter', async () => {
  mockFetchSavedFilters.mockResolvedValue([savedFilter(1, 'Carrefour')])
  mockUpdateSavedFilter.mockImplementation(async (id: number, data: any) => ({ ...savedFilter(id, 'Carrefour'), ...data }))
  mockDeleteSavedFilter.mockResolvedValue(undefined)
  renderPage()
  fireEvent.click(await screen.findByRole('button', { name: 'Carrefour' }))
  fireEvent.click(screen.getByRole('button', { name: 'Rename Carrefour' }))
  fireEvent.change(screen.getByLabelText('New name'), { target: { value: 'Courses' } })
  fireEvent.click(screen.getByRole('button', { name: 'Rename' }))
  await waitFor(() => expect(mockUpdateSavedFilter).toHaveBeenCalledWith(1, { name: 'Courses' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Delete Courses' }))
  fireEvent.click(screen.getByRole('button', { name: 'Confirm delete' }))
  await waitFor(() => expect(mockDeleteSavedFilter).toHaveBeenCalledWith(1))
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Courses' })).not.toBeInTheDocument())
})

test('saved filters reorder by drag and drop', async () => {
  const list = [savedFilter(1, 'A'), savedFilter(2, 'B'), savedFilter(3, 'C')]
  mockFetchSavedFilters.mockResolvedValue(list)
  mockReorderSavedFilters.mockImplementation(async (ids: number[]) => ids.map(id => list.find(f => f.id === id)))
  renderPage()
  const c = (await screen.findByRole('button', { name: 'C' })).parentElement!
  const a = screen.getByRole('button', { name: 'A' }).parentElement!
  fireEvent.dragStart(c)
  fireEvent.dragOver(a)
  fireEvent.drop(a)
  await waitFor(() => expect(mockReorderSavedFilters).toHaveBeenCalledWith([3, 1, 2]))
  const names = screen.getAllByRole('button').map(b => b.textContent)
  expect(names.indexOf('C')).toBeLessThan(names.indexOf('A'))
})

test('a saved filter keeps its date order', async () => {
  mockFetchSavedFilters.mockResolvedValue([savedFilter(1, 'Oldest', { mode: 'advanced', filters: {
    match_mode: 'all', conditions: [{ field: 'payee', operator: 'contains', value: 'sfr', value2: '' }], sort_dir: 'asc' } })])
  renderPage()
  fireEvent.click(await screen.findByRole('button', { name: 'Oldest' }))
  expect(screen.getByRole('button', { name: /Oldest first/ })).toBeInTheDocument()
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({ sort_dir: 'asc' })))
  // Flipping the order on screen makes it a different filter from the saved one.
  expect(screen.getByRole('button', { name: 'Save filter' })).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: /Oldest first/ }))
  expect(screen.getByRole('button', { name: 'Save filter' })).toBeEnabled()
})

test('clearing a saved filter brings the order back to newest first', async () => {
  mockFetchSavedFilters.mockResolvedValue([savedFilter(1, 'To reconcile', { filters: {
    search: '', date_from: '', date_to: '', account_id: 0, category_id: 0,
    amount_min: '', amount_max: '', reconciled: 'false', sort_dir: 'asc' } })])
  renderPage()
  fireEvent.click(await screen.findByRole('button', { name: 'To reconcile' }))
  expect(screen.getByRole('button', { name: /Oldest first/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
  expect(await screen.findByRole('button', { name: /Newest first/ })).toBeInTheDocument()
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({ sort_dir: 'desc' })))
})

test('removing the last advanced condition brings the order back to newest first', async () => {
  mockFetchSavedFilters.mockResolvedValue([savedFilter(1, 'Oldest', { mode: 'advanced', filters: {
    match_mode: 'all', conditions: [{ field: 'payee', operator: 'contains', value: 'sfr', value2: '' }], sort_dir: 'asc' } })])
  renderPage()
  fireEvent.click(await screen.findByRole('button', { name: 'Oldest' }))
  expect(screen.getByRole('button', { name: /Oldest first/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Remove condition' }))
  expect(await screen.findByRole('button', { name: /Newest first/ })).toBeInTheDocument()
})

test('the Tag filter searches by tag, or for transactions with none', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([{ ...groceryOnJoint, tags: [{ id: 4, name: 'Trip', color: null }] }]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchTags.mockResolvedValue([{ id: 4, name: 'Trip', color: null, transaction_count: 1 }])
  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  // The row shows its tags.
  expect(await screen.findByText('#Trip', { selector: '[data-testid="tag-chip"]' })).toBeInTheDocument()

  fireEvent.change(screen.getByLabelText('Tag'), { target: { value: '4' } })
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({ tag_id: 4 })))
  fireEvent.change(screen.getByLabelText('Tag'), { target: { value: '-1' } })
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(
    expect.objectContaining({ untagged: true, tag_id: undefined })))
})

test('opened from a History entry, the list is limited to its transactions until cleared', async () => {
  const group = { first_id: 120, last_id: 21, action: 'updated', source: 'bulk', changed_by_user_id: 1, batch_id: 'abc' }
  window.history.replaceState(null, '', `/?history_group=${encodeURIComponent(JSON.stringify(group))}`)
  mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
  expect(mockSearchTransactions).toHaveBeenLastCalledWith(expect.objectContaining({ history_group: group }))
  expect(screen.getByText(/changed by one History entry/)).toBeInTheDocument()

  fireEvent.click(screen.getByText('Show all transactions'))
  await waitFor(() => expect(mockSearchTransactions).toHaveBeenLastCalledWith(
    expect.objectContaining({ history_group: undefined })))
  expect(window.location.search).not.toContain('history_group')
})

test('Share on WhatsApp sends every filtered row to wa.me', async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([groceryOnJoint]))
  mockFetchAccounts.mockResolvedValue([jointAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockFetchUsers.mockResolvedValue(bobAndAlice)
  const win = { location: { href: '' }, close: vi.fn() }
  const openSpy = vi.spyOn(window, 'open').mockReturnValue(win as unknown as Window)
  onTestFinished(() => openSpy.mockRestore())

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={1} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Grocery')).toBeInTheDocument())

  mockSearchTransactions.mockClear()
  fireEvent.click(screen.getByRole('button', { name: /Share on WhatsApp/ }))

  await waitFor(() => expect(win.location.href).toMatch(/^https:\/\/wa\.me\/\?text=/))
  expect(mockSearchTransactions).toHaveBeenCalledWith(expect.objectContaining({ unpaginated: true, user_id: 1 }))
  const text = decodeURIComponent(win.location.href.slice('https://wa.me/?text='.length))
  expect(text).toContain('*Transactions (1)*')
  expect(text).toContain('• 2026-01-15 Grocery · Salary: *-$100.00*')
  expect(text).toContain('view=transactions')
})


test('Link appears once two rows are ticked and links them; a linked row shows the link icon', async () => {
  const rows = [
    { id: 1, date: '2026-03-12', payee: 'Dr Martin', memo: null, amount: -60, account_id: 1, account_name: 'Checking', currency: 'EUR', category_id: null, category_name: null, splits: [], link_id: null },
    { id: 2, date: '2026-03-18', payee: 'CPAM', memo: null, amount: 42, account_id: 1, account_name: 'Checking', currency: 'EUR', category_id: null, category_name: null, splits: [], link_id: 5 },
  ]
  mockSearchTransactions.mockResolvedValue(searchResult(rows))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  mockCreateTransactionLink.mockResolvedValue({ id: 5, name: null, transactions: rows, totals: [] })

  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)

  await screen.findByText('Dr Martin')
  expect(screen.getAllByLabelText('Linked')).toHaveLength(1)

  fireEvent.click(screen.getByLabelText('Select transaction Dr Martin'))
  expect(screen.queryByRole('button', { name: 'Link' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByLabelText('Select transaction CPAM'))
  fireEvent.click(screen.getByRole('button', { name: 'Link' }))

  const dialog = await screen.findByRole('dialog')
  fireEvent.click(within(dialog).getByRole('button', { name: 'Link' }))
  await waitFor(() => expect(mockCreateTransactionLink).toHaveBeenCalledWith([1, 2], null, null))
})

describe('quick edits on the table row (MYF-90)', () => {
  const groceries = { id: 2, name: 'Groceries', type: 'Expense', splits: [] }

  beforeEach(() => {
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory, groceries])
  })

  test('the pencil turns the payee into a text box; Enter saves it without opening the detail', async () => {
    mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], payee: 'Espresso' })
    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
    mockSearchTransactions.mockClear()

    fireEvent.click(screen.getByLabelText('Rename Coffee'))
    const box = screen.getByRole('textbox', { name: 'Payee' })
    expect(box).toHaveValue('Coffee')
    fireEvent.change(box, { target: { value: '  Espresso ' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    await waitFor(() => expect(mockUpdateTransaction).toHaveBeenCalledWith(1, { payee: 'Espresso' }, null))
    expect(await screen.findByText('Espresso')).toBeInTheDocument()
    expect(screen.queryByRole('textbox', { name: 'Payee' })).not.toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(mockSearchTransactions).not.toHaveBeenCalled()
  })

  test('Escape, a blank or an unchanged payee save nothing', async () => {
    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    fireEvent.click(screen.getByLabelText('Rename Coffee'))
    fireEvent.change(screen.getByRole('textbox', { name: 'Payee' }), { target: { value: 'Other' } })
    fireEvent.keyDown(screen.getByRole('textbox', { name: 'Payee' }), { key: 'Escape' })
    expect(screen.getByText('Coffee')).toBeInTheDocument()

    fireEvent.click(screen.getByLabelText('Rename Coffee'))
    fireEvent.change(screen.getByRole('textbox', { name: 'Payee' }), { target: { value: '   ' } })
    fireEvent.blur(screen.getByRole('textbox', { name: 'Payee' }))

    fireEvent.click(screen.getByLabelText('Rename Coffee'))
    fireEvent.blur(screen.getByRole('textbox', { name: 'Payee' }))

    expect(mockUpdateTransaction).not.toHaveBeenCalled()
  })

  test('the category picker on the row saves the category in place', async () => {
    mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], category_id: 2, category_name: 'Groceries' })
    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    const row = screen.getByText('Coffee').closest('tr')!
    fireEvent.click(within(row).getByLabelText('Change category'))
    fireEvent.click(screen.getByRole('button', { name: 'Groceries' }))

    await waitFor(() => expect(mockUpdateTransaction).toHaveBeenCalledWith(1, { category_id: 2 }, null))
    expect(within(row).getByText('Groceries')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  test('a failed quick edit reloads the list and says why', async () => {
    mockUpdateTransaction.mockRejectedValue(new Error('Server said no'))
    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())
    mockSearchTransactions.mockClear()

    fireEvent.click(screen.getByLabelText('Rename Coffee'))
    fireEvent.change(screen.getByRole('textbox', { name: 'Payee' }), { target: { value: 'Espresso' } })
    fireEvent.keyDown(screen.getByRole('textbox', { name: 'Payee' }), { key: 'Enter' })

    expect(await screen.findByText('Server said no')).toBeInTheDocument()
    expect(mockSearchTransactions).toHaveBeenCalled()
  })
})

test('on a phone, tapping the category on a card changes it without opening the transaction (MYF-90)', async () => {
  const originalMatchMedia = window.matchMedia
  window.matchMedia = ((query: string) => ({
    matches: query === '(max-width: 767px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  })) as unknown as typeof window.matchMedia

  try {
    const groceries = { id: 2, name: 'Groceries', type: 'Expense', splits: [] }
    mockSearchTransactions.mockResolvedValue(searchResult(twoTxns))
    mockFetchAccounts.mockResolvedValue([baseAccount])
    mockFetchCategories.mockResolvedValue([baseCategory, groceries])
    mockUpdateTransaction.mockResolvedValue({ ...twoTxns[0], category_id: 2, category_name: 'Groceries' })

    renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
    await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

    fireEvent.click(screen.getAllByLabelText('Change category')[0])
    fireEvent.click(screen.getByText('Groceries'))

    await waitFor(() => expect(mockUpdateTransaction).toHaveBeenCalledWith(1, { category_id: 2 }, null))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(mockFetchTransaction).not.toHaveBeenCalled()
    expect(screen.queryByLabelText(/^Rename/)).not.toBeInTheDocument()
  } finally {
    window.matchMedia = originalMatchMedia
  }
})

test("the row's category menu is not inside the row, so a dimmed (reconciled) row doesn't dim it (MYF-90)", async () => {
  mockSearchTransactions.mockResolvedValue(searchResult([{ ...twoTxns[0], reconciled: true }]))
  mockFetchAccounts.mockResolvedValue([baseAccount])
  mockFetchCategories.mockResolvedValue([baseCategory])
  renderWithProviders(<TransactionsPage onBack={() => {}} selectedUserId={null} onOpenCategorizer={() => {}} />)
  await waitFor(() => expect(screen.getByText('Coffee')).toBeInTheDocument())

  const row = screen.getByText('Coffee').closest('tr')!
  fireEvent.click(within(row).getByLabelText('Change category'))
  const search = screen.getByPlaceholderText('Search categories…')
  expect(row.contains(search)).toBe(false)
})
