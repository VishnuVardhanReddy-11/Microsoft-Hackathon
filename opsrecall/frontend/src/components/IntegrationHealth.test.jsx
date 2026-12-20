import { render, screen } from '@testing-library/react'
import { vi } from 'vitest'
import IntegrationHealth from './IntegrationHealth'
import * as api from '../services/api'

test('renders each integration state from the API', async () => {
  vi.spyOn(api, 'getIntegrations').mockResolvedValue({
    overall: 'unavailable',
    integrations: [
      { name: 'database', status: 'ok', detail: null },
      { name: 'hindsight', status: 'unavailable', detail: 'timed out' },
      { name: 'gemini', status: 'unconfigured', detail: 'GEMINI_API_KEY is not set' },
    ],
  })
  render(<IntegrationHealth />)
  expect(await screen.findByText('Connected')).toBeInTheDocument()
  expect(screen.getByText('Unavailable')).toBeInTheDocument()
  expect(screen.getByText('Not configured')).toBeInTheDocument()
})

test('shows an error when the API is unreachable', async () => {
  vi.spyOn(api, 'getIntegrations').mockRejectedValue(new Error('network'))
  render(<IntegrationHealth />)
  expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the OpsRecall API.')
})
