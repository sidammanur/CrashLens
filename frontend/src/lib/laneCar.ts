/** The lane car is 34 px wide; its centre sits between 17 px and (100% - 17 px), so it never sticks out of its line. */
export const CAR_W = 34

export const carCentre = (pct: number): string => `calc(${CAR_W / 2}px + (100% - ${CAR_W}px) * ${Math.max(0, Math.min(100, pct)) / 100})`
