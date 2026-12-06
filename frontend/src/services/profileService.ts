import type { ProfileFields, UserProfile } from '../types/profile'

async function requestProfile(options?: RequestInit): Promise<UserProfile> {
  const response = await fetch('/api/profile', options)
  if (!response.ok) {
    if (response.status === 422) {
      throw new Error('Check the profile fields and their length limits, then try again.')
    }
    throw new Error(`Profile request failed (${response.status}). Try again.`)
  }
  return response.json()
}

export function getProfile(signal: AbortSignal): Promise<UserProfile> {
  return requestProfile({ signal })
}

export function updateProfile(fields: Partial<ProfileFields>): Promise<UserProfile> {
  return requestProfile({
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(fields)
  })
}

export function resetProfile(): Promise<UserProfile> {
  return requestProfile({ method: 'DELETE' })
}
