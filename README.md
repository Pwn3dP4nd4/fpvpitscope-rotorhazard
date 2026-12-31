# FPV-PitScope for RotorHazard

A [RotorHazard](https://github.com/RotorHazard/RotorHazard) plugin for
[FPV-PitScope](https://github.com/Pwn3dP4nd4/FPV-PitScope), the 5.8 GHz analog video receiver and spectrum analyzer
for the pits. With it, FPV-PitScope follows the timer:

- it takes the pilots of the current heat with their channels, so you don't type them twice;
- it starts and stops its race monitor when RotorHazard starts and stops the race;
- it takes each pilot's laps, to show in its race report how the video was in each one (needs 0.2.0 or later).

The plugin only reads. It never changes heats, pilots, frequencies or races in RotorHazard.

## Install

It needs RotorHazard 4.3 or later.

From RotorHazard, with internet access:

1. In **Settings**, open **Plugins** and press **Browse Community Plugins**.

   <img src="docs/install/1-settings.png" width="700" alt="The Plugins section of RotorHazard's settings">

2. Open **Utilities**, find *FPV-PitScope* and press **Install**. The list can take a while to load.

   <img src="docs/install/2-install.png" width="700" alt="FPV-PitScope in the list of community plugins, with its Install button">

3. Press **Restart** in the bar that appears at the top, and confirm.

   <img src="docs/install/3-restart.png" width="700" alt="The bar that asks to restart RotorHazard">

4. Back in **Settings → Plugins**, it shows as **Loaded**.

   <img src="docs/install/4-loaded.png" width="700" alt="FPV-PitScope loaded in RotorHazard">

By hand: copy `custom_plugins/fpvpitscope/` into the `plugins` folder of RotorHazard's data directory (usually
`~/rh-data/plugins/`) and restart RotorHazard.

Then in FPV-PitScope (desktop app), on the **Race** tab: **Edit...** next to the heat, write the timer's address in
**RotorHazard** (for example `192.168.1.50`; port 5000 if none is given) and choose **RotorHazard** as the heat.
Its pilots and channels are pinned while no race is running, and the race starts and stops with RotorHazard's.
The web version of FPV-PitScope cannot reach the timer (it runs over https and the browser blocks plain http).

## What it serves

`GET /fpvpitscope/state` on RotorHazard's web server (port 5000 by default):

```json
{
  "format": 1,
  "plugin": "0.2.0",
  "heat": {"id": 3, "name": "Heat 3"},
  "status": "racing",
  "elapsed_ms": 40250,
  "seats": [
    {"seat": 0, "pilot": {"id": 5, "callsign": "Ana", "name": "Ana P"}, "frequency": 5658, "band": "R", "channel": 1,
     "laps": [{"number": 0, "at_ms": 2500, "time_ms": 2500}, {"number": 1, "at_ms": 32500, "time_ms": 30000}]},
    {"seat": 1, "pilot": null, "frequency": 5732, "band": "R", "channel": 3, "laps": []}
  ]
}
```

- `format`: changes only when a field changes meaning or goes away; FPV-PitScope warns when it does not match.
- `heat`: `null` in practice mode.
- `status`: `ready`, `staging`, `racing` or `done`.
- `seats`: one per receiver node. `pilot` is `null` when the seat is empty; `frequency` is `0` and `band` and
  `channel` are `null` when the node is off or on a frequency outside the bands.
- `elapsed_ms`: the race clock now, while racing and until the laps are saved or cleared; `null` otherwise, or if this
  RotorHazard does not give the laps to plugins.
- `laps`: the passes that count, without deleted or late ones, also after a marshal corrects them. `at_ms` is when,
  from the start of the race. `number` is the one RotorHazard shows (`0`: the first pass, unless the race format
  counts it as lap 1).

The endpoint needs no login, like RotorHazard's public pages: it shows the same heat and pilots.

## Development

```sh
python -m unittest discover -s tests
```

The tests build the state from a fake `rhapi`, so they run without RotorHazard.

## License

MIT.

## Español

Plugin de [RotorHazard](https://github.com/RotorHazard/RotorHazard) para
[FPV-PitScope](https://github.com/Pwn3dP4nd4/FPV-PitScope), el receptor de vídeo analógico de 5,8 GHz y analizador
de espectro para boxes. Con él, FPV-PitScope sigue al cronometrador:

- toma los pilotos de la manga actual con sus canales, sin escribirlos dos veces;
- empieza y para su vigilancia de carrera cuando RotorHazard empieza y para la carrera;
- toma las vueltas de cada piloto, para enseñar en su informe cómo fue el vídeo en cada una (desde la 0.2.0).

El plugin solo lee: nunca cambia mangas, pilotos, frecuencias ni carreras en RotorHazard.

**Instalación** (RotorHazard 4.3 o posterior), desde RotorHazard y con internet:

1. En **Settings**, abre **Plugins** y pulsa **Browse Community Plugins**.

   <img src="docs/install/1-settings.png" width="700" alt="El apartado Plugins de los ajustes de RotorHazard">

2. Abre **Utilities**, busca *FPV-PitScope* y pulsa **Install**. La lista puede tardar un poco en cargar.

   <img src="docs/install/2-install.png" width="700" alt="FPV-PitScope en la lista de plugins, con su botón Install">

3. Pulsa **Restart** en la barra que sale arriba y confirma.

   <img src="docs/install/3-restart.png" width="700" alt="La barra que pide reiniciar RotorHazard">

4. De vuelta en **Settings → Plugins**, aparece como **Loaded**.

   <img src="docs/install/4-loaded.png" width="700" alt="FPV-PitScope cargado en RotorHazard">

O a mano: copia `custom_plugins/fpvpitscope/` en la carpeta `plugins` de los datos de RotorHazard (normalmente
`~/rh-data/plugins/`) y reinícialo.

Después, en FPV-PitScope (app de escritorio), en la pestaña
**Race**: **Edit...** junto a la manga, se escribe la dirección del cronometrador en **RotorHazard** (por ejemplo
`192.168.1.50`; sin puerto, el 5000) y se elige **RotorHazard** como manga. Sus pilotos y canales se fijan mientras
no hay carrera, y la carrera empieza y para con la de RotorHazard. La versión web de FPV-PitScope no puede llegar al
cronometrador (va por https y el navegador no deja pedir a un http).

**Qué sirve:** `GET /fpvpitscope/state`, con el JSON de arriba: la manga (`null` en práctica), el estado (`ready`,
`staging`, `racing` o `done`) y un puesto por nodo receptor, con su piloto (`null` si está vacío) y su frecuencia,
banda, canal y vueltas (`laps`: las que cuentan, con su número, cuándo pasó por meta desde la salida y su tiempo, en
milisegundos). `elapsed_ms` es el reloj de la carrera (`null` si no hay). No pide contraseña, como las páginas públicas de RotorHazard.
