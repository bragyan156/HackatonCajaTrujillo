import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <div className="space-y-2">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <Link className="text-primary hover:underline" to="/datasets">
        Back to datasets
      </Link>
    </div>
  )
}
