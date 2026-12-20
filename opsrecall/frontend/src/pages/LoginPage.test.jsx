import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import { AuthProvider } from '../context/AuthContext'
import LoginPage from './LoginPage'
import * as api from '../services/api'

const renderPage = () => render(<MemoryRouter><AuthProvider><LoginPage /></AuthProvider></MemoryRouter>)

beforeEach(() => { sessionStorage.clear(); vi.restoreAllMocks() })

test('login sends credentials and stores the token', async () => {
  vi.spyOn(api, 'login').mockResolvedValue({ access_token: 'tok123' })
  vi.spyOn(api, 'getMe').mockResolvedValue({ name: 'Ann', role: 'admin', organization: { name: 'Acme' } })
  renderPage()
  await userEvent.type(screen.getByLabelText(/email/i), 'ann@acme.com')
  await userEvent.type(screen.getByLabelText(/^password/i), 'correct-horse-battery')
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await waitFor(() => expect(api.login).toHaveBeenCalledWith('ann@acme.com', 'correct-horse-battery'))
  expect(sessionStorage.getItem('opsrecall.token')).toBe('tok123')
})

test('registration rejects a short password client-side without calling the API', async () => {
  vi.spyOn(api, 'register')
  renderPage()
  await userEvent.click(screen.getByText(/create an organization/i))
  await userEvent.type(screen.getByLabelText(/your name/i), 'Ann')
  await userEvent.type(screen.getByLabelText(/organization/i), 'Acme')
  await userEvent.type(screen.getByLabelText(/email/i), 'ann@acme.com')
  await userEvent.type(screen.getByLabelText(/^password/i), 'short')
  await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('at least 10 characters')
  expect(api.register).not.toHaveBeenCalled()
})

test('shows the server error and can toggle password visibility', async () => {
  vi.spyOn(api, 'login').mockRejectedValue({ response: { status: 401, data: { detail: 'Invalid email or password' } } })
  renderPage()
  const pw = screen.getByLabelText(/^password/i)
  expect(pw).toHaveAttribute('type', 'password')
  await userEvent.click(screen.getByRole('button', { name: 'Show password' }))
  expect(pw).toHaveAttribute('type', 'text')
  await userEvent.type(screen.getByLabelText(/email/i), 'ann@acme.com')
  await userEvent.type(pw, 'whatever-password')
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
})
