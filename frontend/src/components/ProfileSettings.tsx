import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { getProfile, resetProfile, updateProfile } from '../services/profileService'
import type { ProfileFields, UserProfile } from '../types/profile'
import './ProfileSettings.css'

const fields: {
  name: keyof ProfileFields
  label: string
  maxLength: number
  multiline?: boolean
}[] = [
  { name: 'display_name', label: 'Display name', maxLength: 80 },
  { name: 'preferred_nickname', label: 'Preferred nickname', maxLength: 80 },
  { name: 'pronouns', label: 'Pronouns', maxLength: 40 },
  { name: 'preferred_language', label: 'Preferred language', maxLength: 60 },
  { name: 'interests', label: 'Interests', maxLength: 300, multiline: true },
  { name: 'personal_description', label: 'Personal description', maxLength: 500, multiline: true },
  { name: 'communication_preferences', label: 'Communication preferences', maxLength: 300, multiline: true }
]

interface ProfileSettingsProps {
  onDismiss: () => void
}

export default function ProfileSettings({ onDismiss }: ProfileSettingsProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [draft, setDraft] = useState<ProfileFields | null>(null)
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (dialog.current && !dialog.current.open) {
      dialog.current.showModal()
    }
  }, [])

  useEffect(() => {
    const request = new AbortController()
    getProfile(request.signal).then(result => {
      if (!request.signal.aborted) {
        setProfile(result)
        setDraft(result)
      }
    }).catch(() => {
      if (!request.signal.aborted) {
        setError('Could not load your profile. Try again.')
      }
    })
    return () => request.abort()
  }, [loadAttempt])

  function close() {
    dialog.current?.close()
    onDismiss()
  }

  async function writeProfile(request: () => Promise<UserProfile>, success: string) {
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const saved = await request()
      setProfile(saved)
      setDraft(saved)
      setNotice(success)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not save your profile.')
    } finally {
      setSaving(false)
    }
  }

  function save(event: FormEvent) {
    event.preventDefault()
    if (!profile || !draft || saving) return

    const changes: Partial<ProfileFields> = {}
    for (const { name } of fields) {
      if ((draft[name] ?? '') !== (profile[name] ?? '')) {
        changes[name] = draft[name]?.trim() || null
      }
    }
    if (Object.keys(changes).length) {
      void writeProfile(() => updateProfile(changes), 'Profile saved.')
    }
  }

  function clearProfile() {
    if (saving || !window.confirm('Clear every field in your profile?')) return
    void writeProfile(resetProfile, 'Profile cleared.')
  }

  const changed = profile && draft && fields.some(({ name }) =>
    (profile[name] ?? '') !== (draft[name] ?? '')
  )

  return (
    <dialog
      ref={dialog}
      className="profile-dialog"
      aria-labelledby="profile-title"
      onCancel={event => {
        event.preventDefault()
        if (!saving) close()
      }}
    >
      <header className="profile-heading">
        <h2 id="profile-title">Profile settings</h2>
        <button
          type="button"
          className="icon-button"
          aria-label="Close profile settings"
          onClick={close}
          disabled={saving}
        >
          ×
        </button>
      </header>

      {draft ? (
        <form className="profile-form" onSubmit={save} aria-busy={saving}>
          <p>These optional details help Anima characters personalize replies across chats.</p>
          <div className="profile-fields">
            {fields.map(({ name, label, maxLength, multiline }) => {
              const Input = multiline ? 'textarea' : 'input'
              return (
                <label key={name} className={multiline ? 'profile-wide-field' : undefined}>
                  {label}
                  <Input
                    name={name}
                    maxLength={maxLength}
                    value={draft[name] ?? ''}
                    disabled={saving}
                    onChange={event => {
                      setDraft({ ...draft, [name]: event.target.value })
                      setNotice('')
                    }}
                  />
                </label>
              )
            })}
          </div>
          {error && <p className="profile-error" role="alert">{error}</p>}
          {notice && <p className="profile-notice" role="status">{notice}</p>}
          <footer className="profile-actions">
            <button type="button" className="profile-clear" onClick={clearProfile} disabled={saving}>
              Reset profile
            </button>
            <button type="submit" className="profile-save" disabled={saving || !changed}>
              {saving ? 'Saving…' : 'Save profile'}
            </button>
          </footer>
        </form>
      ) : error ? (
        <>
          <p className="profile-error" role="alert">{error}</p>
          <button
            type="button"
            className="profile-save"
            onClick={() => {
              setError('')
              setLoadAttempt(attempt => attempt + 1)
            }}
          >
            Retry
          </button>
        </>
      ) : (
        <p role="status">Loading profile…</p>
      )}
    </dialog>
  )
}
