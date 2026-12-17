# A shareable projects table

The `/projects` page lists public projects from D1. A status filter, sortable headers, and page controls update the URL. Router preloads the matching Query entry, the server function reads the requested slice, and Table renders it.

Assume a Start app with the [Query client in router context](router-and-query.md), the shadcn Table component at `@/components/ui/table`, `@tanstack/react-table` 9.3.1, and a local D1 database bound as `DB`. The files below use the stable Start validator API and a Query client with the `query` method.

## Define the database and search schemas

`src/projects/schema.ts`

```ts
import { integer, sqliteTable, text } from 'drizzle-orm/sqlite-core'

export const projects = sqliteTable('projects', {
  id: integer('id').primaryKey(),
  name: text('name').notNull(),
  status: text('status', { enum: ['open', 'closed'] }).notNull(),
  updatedAt: text('updated_at').notNull(), // ISO 8601 UTC
})
```

Use one search schema for the URL and server-function input. This example uses Zod and a single sort column. Defaults handle bookmarked URLs with omitted fields. Decide whether malformed values should reach the route error UI or fall back to defaults.

```ts
// src/projects/input.ts
import { z } from 'zod'

export const MAX_PAGE = 100_000
export const listInput = z.object({
  status: z.enum(['all', 'open', 'closed']).default('all'),
  sort: z.enum(['name', 'updated']).default('updated'),
  desc: z.boolean().default(true),
  page: z.number().int().min(1).max(MAX_PAGE).default(1),
  size: z.union([z.literal(10), z.literal(25), z.literal(50)]).default(25),
})
export type ListInput = z.output<typeof listInput>
```

## Read the page

Generate Workers types for the project's `DB` binding. Verify that it uses local storage and apply the projects schema to the local database. Follow the [Cloudflare setup guidance](../SKILL.md#keep-cloudflare-setup-local-by-default) before making any remote changes.

Define the callable server function in a shared module. Keep D1 access and Drizzle in a server-only module. The example lists public projects. For private lists, enforce scope in both SQL queries and partition or clear the client cache when identity changes.

```ts
// src/projects/projects.functions.ts
import { createServerFn } from '@tanstack/react-start'
import { listInput } from './input'

export const listProjects = createServerFn({ method: 'GET' })
  .validator(listInput)
  .handler(async ({ data }) => {
    const { readProjects } = await import('./projects.server')
    return readProjects(data)
  })
```

```ts
// src/projects/projects.server.ts
import { env } from 'cloudflare:workers'
import { asc, count, desc, eq } from 'drizzle-orm'
import { drizzle } from 'drizzle-orm/d1'
import type { ListInput } from './input'
import { projects } from './schema'

export async function readProjects(input: ListInput) {
  const db = drizzle(env.DB)
  const where = input.status === 'all' ? undefined : eq(projects.status, input.status)
  const column = input.sort === 'name' ? projects.name : projects.updatedAt
  const order = input.desc ? desc(column) : asc(column)
  const [rows, [total]] = await db.batch([
    db.select().from(projects).where(where).orderBy(order, projects.id)
      .limit(input.size).offset((input.page - 1) * input.size),
    db.select({ n: count() }).from(projects).where(where),
  ])
  return { rows, rowCount: total.n }
}
```

Use the validator spelling supported by the installed Start version. Stable Start uses validator and earlier release candidates used inputValidator. [Start server functions](https://tanstack.com/start/latest/docs/framework/react/guide/server-functions) · [Drizzle D1 driver](https://orm.drizzle.team/docs/connect-cloudflare-d1) · [Cloudflare Start setup](https://developers.cloudflare.com/workers/framework-guides/web-apps/tanstack-start/)

## Connect the route

Register sorting and pagination once with `tableFeatures`. The status filter
lives in the route. D1 already filters, sorts, and slices the results, so
Table only needs its built-in core row model. For an existing v8 app, check
the [React migration guide](https://tanstack.com/table/v9/docs/framework/react/guide/migrating)
before adopting this recipe.

```tsx
// src/routes/projects.tsx
import { useMemo } from 'react'
import { queryOptions, useSuspenseQuery } from '@tanstack/react-query'
import { createFileRoute } from '@tanstack/react-router'
import {
  type ColumnDef, functionalUpdate, rowPaginationFeature, rowSortingFeature,
  tableFeatures, useTable,
} from '@tanstack/react-table'
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table'
import { listInput, MAX_PAGE, type ListInput } from '../projects/input'
import { listProjects } from '../projects/projects.functions'

type Project = Awaited<ReturnType<typeof listProjects>>['rows'][number]
const features = tableFeatures({ rowSortingFeature, rowPaginationFeature })
const columns: ColumnDef<typeof features, Project>[] = [
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'status', header: 'Status', enableSorting: false },
  { id: 'updated', accessorKey: 'updatedAt', header: 'Updated' },
]

const projectsQuery = (input: ListInput) => queryOptions({
  queryKey: ['projects', 'list', input],
  queryFn: () => listProjects({ data: input }),
  staleTime: 30_000,
})

export const Route = createFileRoute('/projects')({
  validateSearch: listInput,
  loaderDeps: ({ search: { status, sort, desc, page, size } }) =>
    ({ status, sort, desc, page, size }),
  loader: async ({ context, deps }) => {
    await context.queryClient.query(projectsQuery(deps))
  },
  component: RouteComponent,
})
```

Continue in the same route file. The URL owns the table state. Both the loader and the component use the same normalized input, so a refresh or back navigation selects the corresponding cache entry.

Keep the sorting and pagination values stable between URL changes. Table uses a zero-based page index, while the URL starts at page 1. Every column is visible here, so use `row.getAllCells()`. If you add column hiding, register `columnVisibilityFeature` and use `row.getVisibleCells()`.

```tsx
function RouteComponent() {
  const input = Route.useLoaderDeps()
  const navigate = Route.useNavigate()
  const { data } = useSuspenseQuery(projectsQuery(input))
  const sorting = useMemo(
    () => [{ id: input.sort, desc: input.desc }],
    [input.sort, input.desc],
  )
  const pagination = useMemo(
    () => ({ pageIndex: input.page - 1, pageSize: input.size }),
    [input.page, input.size],
  )

  const table = useTable({
    features, columns, data: data.rows,
    getRowId: row => String(row.id),
    rowCount: data.rowCount,
    pageCount: Math.min(MAX_PAGE, Math.ceil(data.rowCount / input.size)),
    manualSorting: true, manualPagination: true,
    enableMultiSort: false, enableSortingRemoval: false,
    state: { sorting, pagination },
    onSortingChange: (update) => {
      const [next] = functionalUpdate(update, sorting)
      if (next?.id !== 'name' && next?.id !== 'updated') return
      const sort = next.id
      void navigate({ search: prev => ({ ...prev, sort, desc: next.desc, page: 1 }) })
    },
    onPaginationChange: (update) => {
      const next = functionalUpdate(update, pagination)
      const size = next.pageSize
      if (size !== 10 && size !== 25 && size !== 50) return
      const page = size === input.size ? next.pageIndex + 1 : 1
      if (page < 1 || page > MAX_PAGE) return
      void navigate({ search: prev => ({ ...prev, page, size }) })
    },
  })

  return (
    <section>
      <label>
        Status
        <select value={input.status} onChange={event => {
          const status = listInput.shape.status.parse(event.target.value)
          void navigate({ search: prev => ({ ...prev, status, page: 1 }) })
        }}>
          <option value="all">All</option>
          <option value="open">Open</option>
          <option value="closed">Closed</option>
        </select>
      </label>

      <Table aria-label="Projects">
        <TableHeader>
          {table.getHeaderGroups().map(group => (
            <TableRow key={group.id}>
              {group.headers.map(header => {
                const { column } = header
                const sorted = column.getIsSorted()
                const label = <table.FlexRender header={header} />
                return (
                  <TableHead key={header.id} aria-sort={
                    sorted === 'asc' ? 'ascending' : sorted === 'desc' ? 'descending' : undefined
                  }>
                    {column.getCanSort() ? (
                      <button onClick={column.getToggleSortingHandler()}>
                        {label}{sorted === 'asc' ? ' ↑' : sorted === 'desc' ? ' ↓' : ''}
                      </button>
                    ) : label}
                  </TableHead>
                )
              })}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.map(row => (
            <TableRow key={row.id}>
              {row.getAllCells().map(cell => (
                <TableCell key={cell.id}>
                  <table.FlexRender cell={cell} />
                </TableCell>
              ))}
            </TableRow>
          ))}
          {data.rows.length === 0 && (
            <TableRow>
              <TableCell colSpan={columns.length}>No projects on this page.</TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>

      <button disabled={!table.getCanPreviousPage()} onClick={() => table.previousPage()}>
        Previous
      </button>
      <span>Page {input.page} · {data.rowCount} matching projects</span>
      <button disabled={!table.getCanNextPage()} onClick={() => table.nextPage()}>
        Next
      </button>
      {input.page === MAX_PAGE && data.rowCount > MAX_PAGE * input.size && (
        <p>Page limit reached. Narrow the filter to see fewer matches.</p>
      )}
    </section>
  )
}
```

Keep the full count for display and cap the navigable page count at the schema limit. With 1,000,001 matches and a page size of 10, verify that Next advances from 99,999 to 100,000 and is disabled there. If every row must be reachable, use cursor pagination or revisit the limit.

To exercise the round trip, seed the local database with at least 11 open projects and visit `/projects?status=open&size=10&page=2`. The rows should start at the eleventh match and the count should cover all open projects. Sort by name and confirm the URL returns to page 1. Use Back and refresh to recover the original ordering and page. [Router search params](https://tanstack.com/router/latest/docs/framework/react/guide/search-params) · [Table pagination](https://tanstack.com/table/v9/docs/framework/react/guide/pagination) · [Table sorting](https://tanstack.com/table/v9/docs/framework/react/guide/sorting)
