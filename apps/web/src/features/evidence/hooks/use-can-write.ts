import { useMe } from '@/features/auth/hooks/use-me'

/** Advisors (admin, analyst) upload and review evidence; viewers only read it. */
export function useCanWriteEvidence(): boolean {
  const role = useMe().data?.role
  return role === 'admin' || role === 'analyst'
}
