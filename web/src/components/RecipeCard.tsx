import type { Recipe } from '../types'

interface Props {
  recipe: Recipe
  active: boolean
  onOpen: (id: string) => void
}

/** One curated recipe: what it demonstrates and why it's worth running. */
export default function RecipeCard({ recipe, active, onOpen }: Props) {
  return (
    <button
      type="button"
      className={`glass-panel recipe-card ${active ? 'selected' : ''}`}
      onClick={() => onOpen(recipe.id)}
      aria-pressed={active}
    >
      <div className="archetype-icon" aria-hidden="true">{recipe.icon}</div>
      <div className="archetype-name">{recipe.name}</div>
      <p className="muted small">{recipe.description}</p>
      <div className="tag-row">
        {recipe.qualities_evaluated.slice(0, 3).map((q) => (
          <span key={q} className="tag">{q}</span>
        ))}
      </div>
      <div className="muted small recipe-params">
        temperature {recipe.recommended_params.temperature ?? 'default'} · max tokens{' '}
        {recipe.recommended_params.max_tokens ?? 'default'}
      </div>
    </button>
  )
}
