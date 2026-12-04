import type { Character } from '../types/character'

export async function getCharacter(
  characterId: string
): Promise<Character> {

  const response = await fetch(
    `/api/characters/${encodeURIComponent(characterId)}`
  )

  if (!response.ok) {
    throw new Error('Failed to load character.')
  }

  return response.json()
}