export interface ProfileFields {
  display_name: string | null
  preferred_nickname: string | null
  pronouns: string | null
  preferred_language: string | null
  interests: string | null
  personal_description: string | null
  communication_preferences: string | null
}

export interface UserProfile extends ProfileFields {
  created_at: string | null
  updated_at: string | null
}
