---
name: tanstack-start-stack
description: Build React apps with TanStack Start, shadcn/ui, and TanStack Query. Use for component design in Storybook, Router SSR integration, URL-driven queries and tables, or Start server functions backed by Drizzle on Cloudflare D1.
---

# TanStack Start stack

Start with the project's package manager, locked versions, generated route tree, and existing router factory. For new UI, choose shadcn/ui with Base UI primitives. Apply the supplied shadcn preset or design configuration, including fonts, icons, aliases, and theme tokens. For an existing app, inspect components.json and the generated component APIs before adding components. Base UI composition often uses the `render` prop. Use Biome for linting and formatting in new projects, wire `biome check` into the check script, and exclude the generated route tree from formatting. [shadcn/ui Start installation](https://ui.shadcn.com/docs/installation/tanstack) · [Biome setup](https://biomejs.dev/guides/getting-started/)

Name each non-root route’s page function `RouteComponent` and register it as `component: RouteComponent`. Apply this to the index route (`/`) too, renaming a scaffolded `Home` function and its registration together. Keep the root route’s existing component and shell names.

For route data, use Router for shareable state, Query for server-data caching, and Start server functions for typed reads and writes. Follow the [router and loading recipes](references/router-and-query.md) for the request-scoped Query client and the choice between blocking navigation and rendering a pending state.

For searchable, sortable, paginated results, follow the [end-to-end projects table example](references/url-driven-table.md). It connects a Drizzle-backed Start server function to Query, a file route, and a rendered shadcn table with URL-driven controls.

## Keep Cloudflare setup local by default

Prepare binding declarations and migration files in the project. Use local
fixtures for development and check where each binding points before writing
data. A local dev server can still use [remote bindings](https://developers.cloudflare.com/d1/best-practices/local-development/).

Provision remote resources, deploy a Worker, or apply remote migrations only
when the user has authorized the operation for that environment. Check pending
[Durable Object migrations](https://developers.cloudflare.com/durable-objects/reference/durable-objects-migrations/)
before deploying. If authorization is unclear, describe the target and pending
changes and ask before making them.

## Mount one TanStack Devtools host

Install `@tanstack/devtools-vite` as a dev dependency, import `{ devtools }` from it, and place `devtools()` first in the Vite plugins array. Its default `removeDevtoolsOnBuild: true` strips the Devtools host from production builds. [Vite plugin](https://tanstack.com/devtools/latest/docs/vite-plugin)

In `src/routes/__root.tsx`, use `shellComponent: RootDocument` in the root route options. Router passes the routed UI to the shell as `children`. Keep the scaffold’s head configuration and render the Devtools host once inside the document body, with its panels registered inline. [Start document shell](https://tanstack.com/start/latest/docs/framework/react/guide/selective-ssr) · [TanStack Devtools basic setup](https://tanstack.com/devtools/latest/docs/framework/react/basic-setup)

```tsx
import type { ReactNode } from 'react'
import { HeadContent, Scripts } from '@tanstack/react-router'
import { TanStackDevtools } from '@tanstack/react-devtools'
import { ReactQueryDevtoolsPanel } from '@tanstack/react-query-devtools'
import { TanStackRouterDevtoolsPanel } from '@tanstack/react-router-devtools'

function RootDocument({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <HeadContent />
      </head>
      <body>
        {children}
        <TanStackDevtools
          plugins={[
            { name: 'TanStack Query', render: <ReactQueryDevtoolsPanel /> },
            { name: 'TanStack Router', render: <TanStackRouterDevtoolsPanel /> },
          ]}
        />
        <Scripts />
      </body>
    </html>
  )
}
```

Add panels for libraries the app actually uses. For TanStack Form, add `ReactFormDevtoolsPanel` from `@tanstack/react-form-devtools` in the same array. Check the installed plugin's public API for other libraries. If it supplies a plugin factory, call it inline. When working on a CLI-generated setup, fold modules that only re-export a name/render object into this list and preserve any actual provider setup or configuration they contain.

Add a custom panel when it makes a recurring development task easier to reproduce. For example, if several routes render differently for signed-out, member, and admin users, an inline `{ name: 'Session preview', render: <SessionPreviewPanel /> }` entry can switch the local mock session. Keep authorization in the server, and refresh identity-dependent route and query data when switching fixtures. For states confined to one component, use its Storybook stories.

## Iterate on UI with Storybook

Include Storybook in new apps built with this stack. Use the React Vite framework (`@storybook/react-vite`) and import the app's global stylesheet in `.storybook/preview.ts` so shadcn components use the same tokens, fonts, and Tailwind utilities as the app. If the app's Vite config loads Start or Workers plugins that interfere with the preview, point Storybook's `viteConfigPath` at a dedicated config that retains the app's CSS processing and import aliases. [Storybook Vite configuration](https://storybook.js.org/docs/builders/vite)

For a UI change, open or create a colocated `*.stories.tsx` story for the component being designed. Keep URL navigation and server queries in the route, and pass data and callbacks into the view. For example, render the projects table with typed fixture rows and a filtered-empty result so both layouts can be reviewed without running D1. Use args for editable props and a decorator when a component needs a theme or provider. [Storybook decorators](https://storybook.js.org/docs/writing-stories/decorators)

Have the coding agent open the relevant story, exercise the interaction being changed, and inspect the rendered result at the target width as it iterates. For example, check a long project name at mobile width, then open the row menu with the keyboard. After editing, verify the same interaction in the Start route when navigation or data loading is involved.

## Add libraries when the feature needs them

- Use Better Auth when the app needs authentication. [Better Auth’s TanStack Start integration guide](https://better-auth.com/docs/integrations/tanstack)
- Use TanStack Table for column definitions, sorting controls, and pagination. A plain shadcn table suffices for static rows.
- Use TanStack Form for editable records with field validation or multi-step input. Bind shadcn controls to field values, change and blur handlers. Submit through a POST server function and invalidate affected Query keys after success. Keep unsubmitted drafts local. [TanStack Form](https://tanstack.com/form/latest/docs/framework/react/overview)
- Consider TanStack DB for reactive collections, client-side joins, or optimistic edits across views. A Query-backed collection can reuse a Query client and server function. Keep persistence in D1 and choose one cache update path per write. [TanStack DB collections](https://tanstack.com/db/latest/docs/collections/query-collection)

## Choose the AI runtime by feature

- For a model call scoped to a request, such as summarizing a filtered projects list, use TanStack AI in a Start server function. For streaming chat, use a Start server route that returns a TanStack AI stream and consume it with the matching TanStack AI client connection. The Cloudflare adapter can access Workers AI through the server-side AI binding. [TanStack AI Cloudflare adapter](https://tanstack.com/ai/latest/docs/adapters/cloudflare)
- Prefer a Cloudflare Agent when a named user, room, or task needs durable state, scheduled work, or live connections across requests. Each Agent instance is backed by a Durable Object. Choose the instance name to match the unit of coordination and authorize access to that instance. In a shared Worker, export the Agent class, declare its Durable Object binding and SQLite migration in the project configuration, dispatch agent requests with `routeAgentRequest`, and pass other requests to Start. [Cloudflare Agents](https://developers.cloudflare.com/agents/)
- For durable chat with persisted history and reconnectable streams, use Cloudflare's documented pair, `AIChatAgent` and `useAgentChat`. That chat stack uses the Vercel AI SDK. Keep one owner for the conversation history and one matching client/server stream protocol. [Cloudflare chat agents](https://developers.cloudflare.com/agents/agent-class/communication-channels/chat/chat-agents/)
- Combine the two when their roles are distinct. For example, a project Agent can schedule a summary, call TanStack AI on the server, and persist the finished text in its state for connected clients. This composition only passes a result between libraries. Cloudflare also provides `@cloudflare/codemode/tanstack-ai` specifically for exposing Code Mode tools to TanStack AI. [Cloudflare Code Mode integration](https://developers.cloudflare.com/changelog/product-group/ai/4/)
