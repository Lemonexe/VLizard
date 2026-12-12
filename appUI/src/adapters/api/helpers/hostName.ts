import { PORT_NUMBER } from '../../../config.ts';

export const hostName = import.meta.env.VITE_API_BASE_URL ?? `http://localhost:${PORT_NUMBER}`;
