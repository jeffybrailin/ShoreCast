"use client";

import { useEffect, useRef, useCallback } from "react";
import { getSuitabilityColor, getSuitabilityLabel, DEFAULT_CENTER, DEFAULT_ZOOM } from "@/lib/mapConfig";
import type { Beach } from "@/lib/api";

interface ShorecastMapProps {
  beaches: Beach[];
  onSelectBeach?: (id: string) => void;
  selectedId?: string;
}

export default function ShorecastMap({ beaches, onSelectBeach, selectedId }: ShorecastMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<unknown>(null);
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;

  const initMap = useCallback(async (stillAlive: () => boolean) => {
    if (!mapRef.current || mapInstanceRef.current) return;
    const container = mapRef.current;

    const maplibregl = (await import("maplibre-gl")).default;
    if (!stillAlive() || !container.isConnected || mapInstanceRef.current) return;

    const map = new maplibregl.Map({
      container,
      style: "https://demotiles.maplibre.org/style.json",
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      attributionControl: false,
    });

    if (!stillAlive()) {
      map.remove();
      return;
    }
    mapInstanceRef.current = map;
    (window as unknown as { __shorecastMap?: unknown }).__shorecastMap = map;

    map.on("load", () => {
      const geojson: GeoJSON.FeatureCollection = {
        type: "FeatureCollection",
        features: beaches.map((b) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [b.lon, b.lat] },
          properties: {
            id: b.id,
            name: b.name,
            state: b.state,
            score: b.suitability_score,
            color: getSuitabilityColor(b.suitability_score),
            label: getSuitabilityLabel(b.suitability_score),
          },
        })),
      };

      map.addSource("beaches", { type: "geojson", data: geojson });

      map.addLayer({
        id: "beach-glow",
        type: "circle",
        source: "beaches",
        paint: {
          "circle-radius": 22,
          "circle-color": ["get", "color"],
          "circle-opacity": 0.12,
          "circle-blur": 1,
        },
      });

      map.addLayer({
        id: "beach-circles",
        type: "circle",
        source: "beaches",
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, 7, 10, 14],
          "circle-color": ["get", "color"],
          "circle-stroke-width": 2,
          "circle-stroke-color": "#ffffff",
          "circle-opacity": 0.92,
        },
      });

      map.addLayer({
        id: "beach-labels",
        type: "symbol",
        source: "beaches",
        minzoom: 6.2,
        layout: {
          "text-field": ["concat", ["get", "name"], "\n", ["to-string", ["get", "score"]], "/100"],
          "text-size": 11,
          "text-offset": [0, 1.6],
          "text-anchor": "top",
        },
        paint: {
          "text-color": "#ffffff",
          "text-halo-color": "#000000",
          "text-halo-width": 2,
        },
      });

      const picked = selectedRef.current || "";
      map.setPaintProperty("beach-circles", "circle-stroke-width", ["case", ["==", ["get", "id"], picked], 4, 2]);

      map.on("click", "beach-circles", (e) => {
        if (!e.features?.[0]) return;
        const props = e.features[0].properties as Record<string, string | number>;
        const coords = (e.features[0].geometry as GeoJSON.Point).coordinates as [number, number];

        new maplibregl.Popup({ closeButton: true, maxWidth: "280px" })
          .setLngLat(coords)
          .setHTML(
            `<div style="background:#0a0a0a;color:#fff;padding:10px;border-radius:6px;">
              <h3 style="font-size:14px;font-weight:700;margin-bottom:4px;">${props.name}</h3>
              <p style="font-size:11px;color:#888;margin-bottom:8px;">${props.state}</p>
              <div style="display:flex;align-items:center;gap:8px;">
                <span style="background:${props.color};color:#000;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;">${props.label}</span>
                <span style="font-size:20px;font-weight:700;color:${props.color};">${props.score}/100</span>
              </div>
              <p style="font-size:10px;color:#aaa;margin-top:6px;">Catalog guide, not today's forecast.</p>
              ${onSelectBeach ? '<a href="#forecast" style="color:#7dd3fc;text-decoration:underline;font-size:11px">Open forecast overview</a>' : ''}
            </div>`
          )
          .addTo(map);

        onSelectBeach?.(String(props.id));
      });

      map.on("mouseenter", "beach-circles", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "beach-circles", () => {
        map.getCanvas().style.cursor = "";
      });
    });
  }, [beaches, onSelectBeach]);

  useEffect(() => {
    let alive = true;
    void initMap(() => alive);
    return () => {
      alive = false;
      if (mapInstanceRef.current) {
        (mapInstanceRef.current as { remove: () => void }).remove();
        mapInstanceRef.current = null;
      }
    };
  }, [initMap]);

  useEffect(() => {
    const map = mapInstanceRef.current as {
      getLayer?: (id: string) => unknown;
      setPaintProperty?: (layer: string, prop: string, value: unknown) => void;
    } | null;
    if (!map?.getLayer?.("beach-circles") || !map.setPaintProperty) return;
    const id = selectedId || "";
    map.setPaintProperty("beach-circles", "circle-stroke-width", ["case", ["==", ["get", "id"], id], 4, 2]);
    map.setPaintProperty("beach-circles", "circle-radius", [
      "case",
      ["==", ["get", "id"], id],
      12,
      ["interpolate", ["linear"], ["zoom"], 3, 6, 10, 12],
    ]);
  }, [selectedId]);

  return <div ref={mapRef} className="w-full h-full" />;
}
