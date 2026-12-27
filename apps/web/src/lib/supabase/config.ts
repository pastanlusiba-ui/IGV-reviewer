const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

/** Null until the app has been connected to a Supabase project. */
export const supabaseConfig = url && key ? { url, key } : null;
