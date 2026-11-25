# Router context and SSR

In the root route, use `createRootRouteWithContext<{ queryClient: QueryClient }>()({...})`. In the Start router factory, create a fresh client per router so concurrent SSR requests have isolated caches. The integration installs the provider and handles dehydration, streaming, and hydration.

```tsx
import { QueryClient } from '@tanstack/react-query'
import { createRouter } from '@tanstack/react-router'
import { setupRouterSsrQueryIntegration } from '@tanstack/react-router-ssr-query'
import { routeTree } from './routeTree.gen'

export function getRouter() {
  const queryClient = new QueryClient()
  const router = createRouter({
    routeTree,
    context: { queryClient },
    defaultPreload: 'intent',
    defaultPreloadStaleTime: 0,
  })
  setupRouterSsrQueryIntegration({ router, queryClient })
  return router
}
```

Set a query-specific stale time based on how long a cached result is useful. A positive value can avoid an immediate refetch after hydration. Both the loader and component should call the same query options factory with the same inputs.

## Choose when to wait

For required data, wait in the loader and read with `useSuspenseQuery`. A rejected load reaches the route error boundary. The block body also keeps a duplicate copy of the result out of loader data.

```tsx
loader: async ({ context, deps }) => {
  await context.queryClient.query(projectsQuery(deps))
},
```

For secondary data, start the request and let the route render immediately. Use `useQuery(projectsQuery(Route.useLoaderDeps()))` and render pending, error, empty, and success states. The loader starts work during SSR. Plain useQuery alone starts its fetch on the client.

```tsx
loader: ({ context, deps }) => {
  void context.queryClient.query(projectsQuery(deps)).catch(() => {
    // The query observer renders the cached error.
  })
},
```

Returning the promise also blocks navigation. Hook choice is independent of the loader's timing decision. A nonblocking loader can pair with useSuspenseQuery inside a local Suspense boundary to stream that part of the page.

Check the installed QueryClient API. On releases predating `queryClient.query`, use `await ensureQueryData(options)` on the client instance for cache-first required data, or `void queryClient.prefetchQuery(options)` for background loading. The latter absorbs prefetch failures. [Router Query integration](https://tanstack.com/router/latest/docs/integrations/query) · [Query prefetching](https://tanstack.com/query/latest/docs/framework/react/guides/prefetching)
