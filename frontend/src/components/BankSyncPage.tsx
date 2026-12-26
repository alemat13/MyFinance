import { useEffect, useState } from 'react'
import {
  Account,
  BankAccountLink,
  BankConnection,
  BankInstitution,
  createBankConnection,
  deleteBankConnection,
  fetchAccounts,
  fetchBankConnections,
  fetchBankInstitutions,
  reconnectBankConnection,
  refreshBankConnection,
  resyncBankAccountLink,
  syncBankAccountLink,
  updateBankAccountLink,
} from '../api/client'
import { useToast } from '../context/ToastContext'
import { formatServerTimestamp } from '../utils/datetime'
import { getParam, patchQueryParams } from '../utils/urlState'
import { isAdminMode } from '../utils/admin'
import { BackButton, Button, Card, ConfirmDialog, Input, Select, StatusMessage } from './ui'
import AccountPicker from './AccountPicker'

interface Props {
  onBack: () => void
}

function formatValidUntil(iso: string | null): string | null {
  if (!iso) return null
  const hasTimezone = /Z$|[+-]\d{2}:\d{2}$/.test(iso)
  return new Date(hasTimezone ? iso : `${iso}Z`).toLocaleDateString()
}

function consentDaysLeft(iso: string | null): number | null {
  if (!iso) return null
  const hasTimezone = /Z$|[+-]\d{2}:\d{2}$/.test(iso)
  const ms = new Date(hasTimezone ? iso : `${iso}Z`).getTime() - Date.now()
  return Math.ceil(ms / 86_400_000)
}

// Admin mode: fetch one explicit period from the bank again, for a gap the
// normal sync window (last sync minus 7 days) can no longer reach.
function ResyncPeriodForm({ link, onDone }: { link: BankAccountLink; onDone: () => void }) {
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [running, setRunning] = useState(false)
  const { showToast } = useToast()

  const run = () => {
    setRunning(true)
    resyncBankAccountLink(link.id, dateFrom, dateTo)
      .then(result => {
        if (result.status === 'failed') showToast(result.error ?? 'Re-sync failed')
        else showToast(`${result.created_count} transaction(s) imported for that period`, 'success')
        onDone()
      })
      .catch(err => showToast(err.message))
      .finally(() => setRunning(false))
  }

  return (
    <div className="mt-2 p-2 rounded-md border border-red-300 dark:border-red-800">
      <div className="text-[13px] font-medium mb-1">
        Re-sync a period <span className="text-[11px] font-semibold uppercase text-red-600 dark:text-red-400">Admin</span>
      </div>
      <div className="flex flex-wrap gap-2 items-end">
        <div>
          <label className="block text-[12px] text-slate-500 dark:text-slate-400" htmlFor={`resync-from-${link.id}`}>From</label>
          <Input id={`resync-from-${link.id}`} type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} />
        </div>
        <div>
          <label className="block text-[12px] text-slate-500 dark:text-slate-400" htmlFor={`resync-to-${link.id}`}>To</label>
          <Input id={`resync-to-${link.id}`} type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} />
        </div>
        <Button
          variant="secondary"
          onClick={run}
          disabled={link.account_id === null || running || !dateFrom || !dateTo || dateFrom > dateTo}
        >
          {running ? 'Re-syncing...' : 'Re-sync period'}
        </Button>
      </div>
      <p className="text-[12px] text-slate-500 dark:text-slate-400 mt-1">
        Transactions already in MyFinance are skipped. The last sync date doesn't change. Banks allow about 4 calls a
        day and often only 90 days back.
      </p>
    </div>
  )
}

export default function BankSyncPage({ onBack }: Props) {
  const [connections, setConnections] = useState<BankConnection[]>([])
  const [accounts, setAccounts] = useState<Account[]>([])
  const [institutions, setInstitutions] = useState<BankInstitution[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [institutionsError, setInstitutionsError] = useState<string | null>(null)
  const [selectedInstitution, setSelectedInstitution] = useState('')
  const [connecting, setConnecting] = useState(false)
  const [syncingLinkId, setSyncingLinkId] = useState<number | null>(null)
  const [savingLinkId, setSavingLinkId] = useState<number | null>(null)
  const [refreshingId, setRefreshingId] = useState<number | null>(null)
  const [reconnectingId, setReconnectingId] = useState<number | null>(null)
  const [disconnecting, setDisconnecting] = useState<BankConnection | null>(null)
  const [adminMode] = useState(isAdminMode)
  const { showToast } = useToast()

  const load = () => {
    setLoading(true)
    Promise.all([fetchBankConnections(), fetchAccounts()])
      .then(([c, a]) => { setConnections(c); setAccounts(a) })
      .catch(err => { console.error(err); setError(err.message) })
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  // Loaded separately from the rest: the institution list is a live call to
  // Enable Banking, so it fails on its own (no credentials configured yet,
  // provider down) without taking the already-connected banks down with it.
  useEffect(() => {
    fetchBankInstitutions('FR')
      .then(setInstitutions)
      .catch(err => setInstitutionsError(err.message))
  }, [])

  useEffect(() => {
    const status = getParam('bank')
    if (!status) return
    const reconnectedId = Number(getParam('connection'))
    patchQueryParams({ bank: undefined, connection: undefined })
    if (status === 'reconnected') { catchUp(reconnectedId); return }
    if (status === 'connected') showToast('Bank connected', 'success')
    else if (status === 'no-account') showToast('Access renewed, but the bank named no account')
    else showToast('The bank connection was not completed')
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Back from renewing a bank's access: sync its accounts straight away, so
  // what was missed while the access was expired comes in with no other step.
  const catchUp = async (connectionId: number) => {
    showToast('Bank reconnected, syncing its accounts...', 'success')
    try {
      const connection = (await fetchBankConnections()).find(c => c.id === connectionId)
      const links = (connection?.accounts ?? []).filter(l => l.account_id !== null && l.sync_enabled)
      let created = 0
      let failed = 0
      for (const link of links) {
        setSyncingLinkId(link.id)
        const result = await syncBankAccountLink(link.id)
        created += result.created_count
        if (result.status === 'failed') failed += 1
      }
      if (failed > 0) showToast(`${failed} account(s) could not be synced`)
      else if (links.length > 0) showToast(`${created} transaction(s) imported`, 'success')
    } catch (err) {
      showToast((err as Error).message)
    } finally {
      setSyncingLinkId(null)
      load()
    }
  }

  const reconnect = (connection: BankConnection) => {
    setReconnectingId(connection.id)
    reconnectBankConnection(connection.id)
      .then(result => { window.location.href = result.authorization_url })
      .catch(err => { showToast(err.message); setReconnectingId(null) })
  }

  const connect = () => {
    if (!selectedInstitution) { showToast('Pick a bank first'); return }
    setConnecting(true)
    createBankConnection(selectedInstitution)
      .then(result => { window.location.href = result.authorization_url })
      .catch(err => { showToast(err.message); setConnecting(false) })
  }

  const saveLink = (link: BankAccountLink, changes: Partial<BankAccountLink>) => {
    setSavingLinkId(link.id)
    const next = { ...link, ...changes }
    updateBankAccountLink(link.id, {
      account_id: next.account_id,
      sync_enabled: next.sync_enabled,
      sync_from_date: next.sync_from_date,
    })
      .then(() => load())
      .catch(err => showToast(err.message))
      .finally(() => setSavingLinkId(null))
  }

  const syncNow = (link: BankAccountLink) => {
    setSyncingLinkId(link.id)
    syncBankAccountLink(link.id)
      .then(result => {
        if (result.status === 'failed') showToast(result.error ?? 'Sync failed')
        else showToast(`${result.created_count} transaction(s) imported`, 'success')
        load()
      })
      .catch(err => showToast(err.message))
      .finally(() => setSyncingLinkId(null))
  }

  const refreshAccounts = (connection: BankConnection) => {
    setRefreshingId(connection.id)
    refreshBankConnection(connection.id)
      .then(updated => {
        if (updated.accounts.length === 0) showToast('The bank still names no account')
        else showToast(`${updated.accounts.length} account(s) found`, 'success')
        load()
      })
      .catch(err => showToast(err.message))
      .finally(() => setRefreshingId(null))
  }

  const runDisconnect = () => {
    const connection = disconnecting
    setDisconnecting(null)
    if (!connection) return
    deleteBankConnection(connection.id)
      .then(() => { showToast('Bank disconnected', 'success'); load() })
      .catch(err => showToast(err.message))
  }

  if (error) {
    return <StatusMessage error={error} />
  }

  const openAccounts = accounts.filter(a => !a.archived)

  return (
    <div>
      <BackButton onClick={onBack} />
      <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-1">Bank Sync</h2>
      <p className="text-[13px] text-slate-500 dark:text-slate-400 mt-0 mb-4">
        Connect a bank to pull its transactions in automatically. Imported transactions arrive
        uncategorized with the usual default split, so you categorize them exactly as you would a
        manual one. A bank's consent expires after about 90 days: press Reconnect to renew it.
      </p>

      <StatusMessage loading={loading} />

      {!loading && (
        <Card className="p-3 max-w-xl mb-4">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-2">Connect a bank</h3>
          {institutionsError ? (
            <p className="text-[13px] text-negative">
              The bank list is unavailable: {institutionsError}
            </p>
          ) : (
            <div className="flex flex-wrap gap-2">
              <Select
                value={selectedInstitution}
                onChange={e => setSelectedInstitution(e.target.value)}
                className="flex-1 min-w-[12rem]"
                aria-label="Bank"
              >
                <option value="">Select a bank...</option>
                {institutions.map(i => (
                  <option key={i.name} value={i.name}>{i.name}</option>
                ))}
              </Select>
              <Button onClick={connect} disabled={connecting}>
                {connecting ? 'Redirecting...' : 'Connect'}
              </Button>
            </div>
          )}
          {connections.some(c => c.aspsp_name === selectedInstitution) && (
            <p className="text-[13px] text-slate-500 dark:text-slate-400 mt-2">
              This bank is already connected. To renew its access, press Reconnect on its card below. Connect it
              again only for another login.
            </p>
          )}
        </Card>
      )}

      {!loading && connections.length === 0 && (
        <p className="text-[13px] text-slate-400">No bank connected yet.</p>
      )}

      {!loading && connections.map(connection => {
        const daysLeft = consentDaysLeft(connection.access_valid_until)
        const expired = daysLeft !== null && daysLeft <= 0
        const renewSoon = daysLeft !== null && daysLeft <= 7
        return (
          <Card key={connection.id} className="p-3 max-w-xl mb-4">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {connection.aspsp_name}
              </h3>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant={renewSoon ? 'primary' : 'secondary'}
                  onClick={() => reconnect(connection)}
                  disabled={reconnectingId !== null}
                >
                  {reconnectingId === connection.id ? 'Redirecting...' : 'Reconnect'}
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => refreshAccounts(connection)}
                  disabled={refreshingId === connection.id}
                >
                  {refreshingId === connection.id ? 'Refreshing...' : 'Refresh accounts'}
                </Button>
                <Button variant="danger" onClick={() => setDisconnecting(connection)}>
                  Disconnect
                </Button>
              </div>
            </div>

            {connection.access_valid_until && (
              <p className={`text-[13px] mb-2 ${renewSoon ? 'text-negative' : 'text-slate-500 dark:text-slate-400'}`}>
                {expired ? 'Access expired on' : 'Access valid until'} {formatValidUntil(connection.access_valid_until)}
                {renewSoon && (expired ? '. Press Reconnect to resume syncing.' : '. Press Reconnect to keep syncing.')}
              </p>
            )}
            {connection.last_error && (
              <p className="text-[13px] text-negative mb-2">{connection.last_error}</p>
            )}

            {connection.accounts.length === 0 && (
              <p className="text-[13px] text-slate-400">
                This consent named no account. Check your Enable Banking application has an
                account linked for this bank, then press "Refresh accounts" — the consent
                itself is still valid, so that doesn't send you back to the bank.
              </p>
            )}

            {connection.accounts.map(link => (
              <div key={link.id} className="border-t border-slate-200 dark:border-slate-700 pt-2 mt-2">
                <p className="text-[13px] text-slate-700 dark:text-slate-200 font-medium">
                  {link.remote_name ?? 'Account'} {link.currency && <span className="font-normal text-slate-400">({link.currency})</span>}
                </p>
                {link.iban && <p className="text-[13px] text-slate-400 mb-2">{link.iban}</p>}

                <div className="flex flex-wrap gap-2 items-end mb-2">
                  <div className="flex-1 min-w-[10rem]">
                    <label className="block text-[13px] text-slate-500 dark:text-slate-400 mb-1" htmlFor={`link-account-${link.id}`}>
                      Feeds MyFinance account
                    </label>
                    <AccountPicker
                      id={`link-account-${link.id}`}
                      accounts={openAccounts}
                      value={link.account_id}
                      onChange={id => saveLink(link, { account_id: id })}
                      placeholder="Not linked"
                      className="w-full"
                      disabled={savingLinkId === link.id}
                    />
                  </div>
                  <div>
                    <label className="block text-[13px] text-slate-500 dark:text-slate-400 mb-1" htmlFor={`link-from-${link.id}`}>
                      Import from
                    </label>
                    <Input
                      id={`link-from-${link.id}`}
                      type="date"
                      value={link.sync_from_date ?? ''}
                      onChange={e => saveLink(link, { sync_from_date: e.target.value || null })}
                      disabled={savingLinkId === link.id || link.account_id === null}
                    />
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 items-center">
                  <Button
                    variant="secondary"
                    onClick={() => syncNow(link)}
                    disabled={link.account_id === null || syncingLinkId === link.id}
                  >
                    {syncingLinkId === link.id ? 'Syncing...' : 'Sync now'}
                  </Button>
                  <label className="text-[13px] text-slate-500 dark:text-slate-400 flex items-center gap-1">
                    <input
                      type="checkbox"
                      checked={link.sync_enabled}
                      onChange={e => saveLink(link, { sync_enabled: e.target.checked })}
                      disabled={link.account_id === null}
                    />
                    Sync automatically
                  </label>
                </div>

                {adminMode && link.account_id !== null && <ResyncPeriodForm link={link} onDone={load} />}

                {link.last_synced_at && (
                  <p className="text-[13px] text-slate-500 dark:text-slate-400 mt-2">
                    Last sync: {formatServerTimestamp(link.last_synced_at)} —{' '}
                    <span className={link.last_sync_status === 'failed' ? 'text-negative' : 'text-green-600 dark:text-green-400'}>
                      {link.last_sync_status}
                    </span>
                    {link.last_sync_status === 'success' && ` (${link.last_imported_count} imported)`}
                    {link.last_sync_status === 'failed' && link.last_sync_error && (
                      <span className="block text-negative">{link.last_sync_error}</span>
                    )}
                  </p>
                )}
              </div>
            ))}
          </Card>
        )
      })}

      <ConfirmDialog
        isOpen={disconnecting !== null}
        title="Disconnect bank"
        message="This revokes the consent at the bank and stops future syncs. Transactions already imported are kept, but the account links are lost. To renew an expired access, use Reconnect instead."
        confirmLabel="Disconnect"
        onConfirm={runDisconnect}
        onCancel={() => setDisconnecting(null)}
      />
    </div>
  )
}
