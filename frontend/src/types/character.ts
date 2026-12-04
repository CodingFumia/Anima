export interface ExpressionConfig {
  image: string
  description: string
}

export interface Character {
  id: string
  name: string
  description: string
  default_expression: string
  expressions: Record<string, ExpressionConfig>
}