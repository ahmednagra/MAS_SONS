// The only place an endpoint path string is allowed to exist.
export const ENDPOINTS = {
  STOCK: {
    LIST: '/stock',
    BY_SLUG: (slug: string) => `/stock/${slug}`,
    INSIGHTS: (slug: string) => `/stock/${slug}/insights`,
    COUNT: '/stock/count',
    FACETS: '/stock/facets',
    // Bounded batch lookup (backend caps at 50 ids) — preserves caller-supplied order.
    BY_IDS: '/stock/by-ids',
    // Staff-only: every status, not just what buyers see.
    ADMIN_LIST: '/admin/stock',
    ADMIN_BY_SLUG: (slug: string) => `/admin/stock/${slug}`,
    ADMIN_UPDATE_STATUS: (id: string) => `/admin/stock/${id}/status`,
    ADMIN_UPDATE_DETAILS: (id: string) => `/admin/stock/${id}`,
    ADMIN_FEATURES: (id: string) => `/admin/stock/${id}/features`,
    ADMIN_PHOTOS: (id: string) => `/admin/stock/${id}/images`,
    ADMIN_PHOTO_ORDER: (id: string) => `/admin/stock/${id}/images/order`,
    ADMIN_PHOTO: (id: string, photoId: string) => `/admin/stock/${id}/images/${photoId}`,
    ADMIN_PHOTO_RESTORE: (id: string, photoId: string) => `/admin/stock/${id}/images/${photoId}/restore`,
    ADMIN_SHEET: (id: string) => `/admin/stock/${id}/auction-sheet`,
  },
  // Sellers' personal data, yen prices and the dealer ledger: buying staff only (ADD_UNIT: any staff).
  BUYING: {
    ADD_UNIT: '/admin/stock',
    TRADE: (unitId: string) => `/admin/stock/${unitId}/buying`,
    COSTS: (unitId: string) => `/admin/stock/${unitId}/costs`,
    COST: (unitId: string, costId: string) => `/admin/stock/${unitId}/costs/${costId}`,
    LEDGER: '/admin/ledger',
    LEDGER_EXPORT: '/admin/ledger/export',
    LEDGER_CORRECT: (id: string) => `/admin/ledger/${id}/corrections`,
  },
  // Names in English and Japanese: makes, models, types, fuels, drivetrains, ports.
  REFERENCE: {
    LIST: '/reference',
    ADMIN_LIST: (kind: string) => `/admin/reference?kind=${kind}`,
    ADMIN_ADD: '/admin/reference',
    ADMIN_TERM: (id: string) => `/admin/reference/${id}`,
  },
  SOURCING_REQUESTS: {
    CREATE: '/sourcing-requests',
  },
  QUOTE_REQUESTS: {
    CREATE: '/quote-requests',
    LIST: '/quote-requests',
    DETAIL: (id: string) => `/quote-requests/${id}`,
  },
  // Identity always comes from the auth cookie server-side — never a client-supplied id in the URL.
  FAVORITES: {
    LIST: '/favorites',
    ADD: '/favorites',
    REMOVE: (unitId: string) => `/favorites/${unitId}`,
  },
  SAVED_SEARCHES: {
    LIST: '/saved-searches',
    CREATE: '/saved-searches',
    UPDATE: (id: string) => `/saved-searches/${id}`,
    DELETE: (id: string) => `/saved-searches/${id}`,
  },
  ORDERS: {
    LIST: '/orders',
    DETAIL: (id: string) => `/orders/${id}`,
    FULFILLMENT: (id: string) => `/orders/${id}/fulfillment-details`,
  },
  NOTIFICATIONS: {
    LIST: '/notifications',
    MARK_READ: (id: string) => `/notifications/${id}/read`,
    MARK_ALL_READ: '/notifications/read-all',
    PREFERENCES: '/notifications/preferences',
  },
  REVIEWS: {
    LIST: '/reviews',
    CREATE: '/reviews',
    REPORT: (id: string) => `/reviews/${id}/report`,
  },
  UPLOADS: {
    CREATE: '/uploads',
  },
  DESTINATIONS: {
    LIST: '/destinations',
    INFO: (country: string) => `/destinations/${country}`,
  },
  AUTH: {
    ME: '/auth/me',
    REGISTER: '/auth/register',
    LOGIN: '/auth/login',
    LOGOUT: '/auth/logout',
    REFRESH: '/auth/refresh',
    MAGIC_LINK_REQUEST: '/auth/magic-link/request',
    MAGIC_LINK_VERIFY: '/auth/magic-link/verify',
    GOOGLE: '/auth/google',
  },
  BUYBACK_LEADS: {
    CREATE: '/buyback-leads',
  },
};
