# Blood GDI 0.1.0

<img src="../docs/assets/packages/gdi.svg" width="48" height="48" alt="">

A Windows **offscreen** 2D renderer using real GDI, with a bounded scene of
draw commands and caller-owned RGBA pixels. No windows, desktop capture,
input hooks or external surfaces. [Русский](README.ru.md).

```blood
fn badge() -> Vec<u8> needs { gdi.Native } fails { gdi.Error } {
    let crimson = gdi.Color { red:214,green:25,blue:52 }
    let scene = gdi.Scene { width:240,height:100,commands:[
        gdi.Draw.FillRect {
            area:gdi.Rect { x:10,y:10,width:220,height:80 }, color:crimson
        },
        gdi.Draw.Text {
            at:gdi.Point { x:28,y:30 }, value:"BLOOD", font:"Arial",
            pixel_size:30, color:gdi.Color { red:255,green:255,blue:255 }
        }
    ] }
    gdi.png(gdi.render(scene)?)?
}
```

Wire `provide { gdi.Native } { ... }` in an application with dependency
`Dep { name:"gdi", allow_ffi:true }`. No filesystem, process, network or
desktop-capture permission is required. Native code links `gdi32` on Windows.

| API | Behavior |
|---|---|
| `Scene { width,height,background,commands }` | RGB background, ordered compositing, default white |
| `Draw.Line { from,to,color,width }` | GDI solid line; last endpoint follows GDI's exclusive-end convention; a zero-length line paints one pixel |
| `Draw.FillRect / StrokeRect` | Filled rectangle / no fill with solid stroke |
| `Draw.FillEllipse / StrokeEllipse` | Filled ellipse / no fill with solid stroke |
| `Draw.Text { at,value,font,pixel_size,color }` | Single-line Unicode, transparent background; local named font (GDI may substitute a fallback) |
| `validate(scene)?` | Portable, pure dimensions/coordinates/operation/aggregate budget checks |
| `render(scene)? -> Image` | Windows GDI, top-down row-major RGBA8; alpha is always 255 |
| `png(image)? -> Vec<u8>` | Real lossless PNG RGBA8 with zlib + CRC; portable, pure, no system decoder or library dependency |

Coordinates are zero-based pixels. Rectangles must fit into the image; right
and bottom boundaries are exclusive. Stroke edges and long text are clipped
by the surface. Stroke widths 1–64 px, font size 6–256 px, font name ≤31
UTF-16 units, text ≤1024 UTF-16 units. Up to 4096×4096 px and 1024 commands,
with aggregate conservative drawing-cost limit of 128 Mi pixel-work units.
Text does not interpret line breaks, markup or paths; only a local font-family
name is passed to the OS. GDI rasterization and fonts depend on the machine.

No persistent handles are returned. The native renderer creates a private
memory DC and a DIB section, restores previously selected GDI objects, and
releases them before returning. It never accepts a caller's HWND/HDC or samples
another surface. On Linux and macOS, validate and PNG work; render fails with
`Unsupported`. PNG accepts a tightly packed RGBA8 `Image` and preserves its
alpha (GDI-produced images are opaque). The application chooses how/where to
save the bytes.

**QA:** `blood test --frozen -k gdi.checks --engine native`; run
`python blood-gdi/qa/check_gdi.py` for a native integration probe (actual GDI on
Windows; independent PNG decoding and Unsupported handling on Linux).
`--cc /path/to/x86_64-w64-mingw32-clang` cross-links the same Windows probe
without claiming Windows execution. The test only draws synthetic pixels.
