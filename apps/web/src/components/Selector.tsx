import { useEffect, useId, useRef, useState } from 'react'
import * as Select from '@radix-ui/react-select'
import { CaretDownIcon, CaretUpIcon, CheckIcon } from '@phosphor-icons/react'

interface Opcion {
  valor: string
  etiqueta: string
}

export function Selector({
  etiqueta,
  valor,
  opciones,
  cambiar,
}: {
  etiqueta: string
  valor: string
  opciones: Opcion[]
  cambiar: (valor: string) => void
}) {
  const id = useId()
  const contenedor = useRef<HTMLDivElement>(null)
  const [portal, setPortal] = useState<HTMLDialogElement | undefined>()

  useEffect(() => {
    setPortal(contenedor.current?.closest('dialog') ?? undefined)
  }, [])

  return (
    <div ref={contenedor}>
      <label htmlFor={id} className="mb-2 block text-meta text-tinta-2">{etiqueta}</label>
      <Select.Root value={valor} onValueChange={cambiar}>
        <Select.Trigger id={id} aria-label={etiqueta} className="group flex min-h-12 w-full items-center justify-between gap-3 rounded-xl border border-divisor bg-superficie-alta px-4 py-3 text-left text-dato text-white transition-colors duration-150 hover:border-divisor-alto hover:bg-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-tinta-2 data-[state=open]:border-divisor-alto">
          <Select.Value />
          <Select.Icon asChild>
            <CaretDownIcon className="size-4 shrink-0 text-tinta-2 transition-transform duration-200 group-data-[state=open]:rotate-180 motion-reduce:transition-none" aria-hidden />
          </Select.Icon>
        </Select.Trigger>
        <Select.Portal container={portal}>
          <Select.Content position="popper" sideOffset={8} collisionPadding={16} className="selector-opciones z-50 max-h-[min(320px,var(--radix-select-content-available-height))] w-[var(--radix-select-trigger-width)] overflow-hidden rounded-xl border border-divisor-alto bg-superficie-alta p-1.5 text-tinta shadow-[0_12px_36px_rgb(0_0_0/0.4)]">
            <Select.ScrollUpButton className="flex justify-center py-1 text-tinta-2"><CaretUpIcon size={16} aria-hidden /></Select.ScrollUpButton>
            <Select.Viewport>
              {opciones.map((opcion) => (
                <Select.Item key={opcion.valor} value={opcion.valor} className="relative flex min-h-11 cursor-pointer items-center rounded-lg py-2.5 pr-10 pl-3 text-dato outline-none transition-colors duration-100 data-[highlighted]:bg-hover data-[state=checked]:bg-white/10 data-[state=checked]:text-white">
                  <Select.ItemText>{opcion.etiqueta}</Select.ItemText>
                  <Select.ItemIndicator className="absolute right-3 inline-flex items-center"><CheckIcon size={16} aria-hidden /></Select.ItemIndicator>
                </Select.Item>
              ))}
            </Select.Viewport>
            <Select.ScrollDownButton className="flex justify-center py-1 text-tinta-2"><CaretDownIcon size={16} aria-hidden /></Select.ScrollDownButton>
          </Select.Content>
        </Select.Portal>
      </Select.Root>
    </div>
  )
}
