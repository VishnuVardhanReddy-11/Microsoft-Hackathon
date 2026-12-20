import IntegrationHealth from '../components/IntegrationHealth'

export default function StatusPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold">System status</h1>
        <p className="text-sm text-slate-400">Live connectivity to the services OpsRecall depends on.</p>
      </header>
      <IntegrationHealth />
    </div>
  )
}
