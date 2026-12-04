import { zodResolver } from '@hookform/resolvers/zod'
import { PlusIcon, TrashIcon } from '@phosphor-icons/react'
import { useFieldArray, useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { EMPTY_ENTRY, type ReviewValues, reviewSchema, toReviewValues } from '../schemas/evidence-schema'
import { DOCUMENT_TYPE_LABELS, DOCUMENT_TYPES, type Evidence, MOVEMENT_LABELS, MOVEMENTS } from '../types'

interface Props {
  evidence: Evidence
  onSubmit: (values: ReviewValues) => Promise<unknown> | void
  error?: string | undefined
}

const ERROR = 'mt-1 text-meta text-critico'

/** The advisor checks every line read from the image and fixes what was misread. */
export function FormularioRevision({ evidence, onSubmit, error }: Props) {
  const { register, control, handleSubmit, formState: { errors, isSubmitting, isDirty } } = useForm<ReviewValues>({
    resolver: zodResolver(reviewSchema),
    defaultValues: toReviewValues(evidence),
  })
  const { fields, append, remove } = useFieldArray({ control, name: 'entries' })
  const warnings = evidence.extraction?.warnings ?? []
  return (
    <form className="space-y-5" noValidate onSubmit={handleSubmit(onSubmit)}>
      {warnings.length > 0 ? (
        <div className="rounded-control bg-superficie-alta p-4 text-dato text-tinta-2">
          <p className="font-medium text-white">Revisa estos puntos antes de confirmar:</p>
          <ul className="mt-2 list-disc pl-5">{warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </div>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-4">
        <label className="block text-meta text-tinta-2">Tipo de documento
          <select className="campo mt-2" {...register('document_type')}>
            {DOCUMENT_TYPES.map((t) => <option key={t} value={t}>{DOCUMENT_TYPE_LABELS[t]}</option>)}
          </select>
        </label>
        <label className="block text-meta text-tinta-2">Fecha del documento
          <input type="date" className="campo mt-2" {...register('document_date')} />
          {errors.document_date ? <span className={`block ${ERROR}`}>{errors.document_date.message}</span> : null}
        </label>
        <label className="block text-meta text-tinta-2">Moneda
          <input maxLength={3} className="campo mt-2" {...register('currency')} />
          {errors.currency ? <span className={`block ${ERROR}`}>{errors.currency.message}</span> : null}
        </label>
        <label className="block text-meta text-tinta-2">Total del documento
          <input inputMode="decimal" className="campo mt-2" {...register('total')} />
          {errors.total ? <span className={`block ${ERROR}`}>{errors.total.message}</span> : null}
        </label>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-dato">
          <caption className="sr-only">Líneas</caption>
          <thead className="border-b border-divisor text-meta text-gris">
            <tr><th className="py-3 pr-3 font-medium">Descripción</th><th className="py-3 pr-3 font-medium">Fecha</th><th className="py-3 pr-3 font-medium">Tipo</th><th className="py-3 pr-3 text-right font-medium">Monto</th><th className="py-3"><span className="sr-only">Quitar</span></th></tr>
          </thead>
          <tbody>
            {fields.map((field, index) => {
              const lineErrors = errors.entries?.[index]
              return (
                <tr key={field.id} className="border-b border-divisor align-top">
                  <td className="py-3 pr-3"><input className="campo" aria-label={`Línea ${index + 1} descripción`} {...register(`entries.${index}.description`)} /></td>
                  <td className="py-3 pr-3"><input type="date" className="campo" aria-label={`Línea ${index + 1} fecha`} {...register(`entries.${index}.entry_date`)} /></td>
                  <td className="py-3 pr-3">
                    <select className="campo" aria-label={`Línea ${index + 1} tipo`} {...register(`entries.${index}.movement`)}>
                      {MOVEMENTS.map((m) => <option key={m} value={m}>{MOVEMENT_LABELS[m]}</option>)}
                    </select>
                  </td>
                  <td className="py-3 pr-3">
                    <input className="campo text-right" inputMode="decimal" aria-label={`Línea ${index + 1} monto`} aria-invalid={Boolean(lineErrors?.amount)} {...register(`entries.${index}.amount`)} />
                    {lineErrors?.amount ? <p className={ERROR}>{lineErrors.amount.message}</p> : null}
                  </td>
                  <td className="py-3"><Boton type="button" variante="discreto" tamano="compacto" aria-label={`Quitar línea ${index + 1}`} onClick={() => remove(index)}><TrashIcon size={16} aria-hidden /></Boton></td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Boton type="button" tamano="compacto" onClick={() => append({ ...EMPTY_ENTRY })}><PlusIcon size={16} aria-hidden />Agregar línea</Boton>
        <Boton type="submit" variante="principal" tamano="compacto" disabled={isSubmitting || !isDirty}>{isSubmitting ? 'Guardando…' : 'Guardar correcciones'}</Boton>
      </div>
      {error ? <p role="alert" className="text-dato text-critico">{error}</p> : null}
    </form>
  )
}
