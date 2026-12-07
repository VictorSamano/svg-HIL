# Didactic Hardware-in-the-Loop Platform: A Low-Cost Open-Source Approach

**IEEE LATAM Submission ID**: 9619

---

## 👨‍🔬 Autores

- Ing. Jesús Gerardo Carranco Martínez
- Ing. Shadai Ararita Ojeda Mancera    
- Dr. Juan Jose Martínez Nolasco 
- Dra. Coral Martínez Nolasco 
- Dr. Juan Pablo Aguilera Álvarez
- Dr. Víctor Manuel Sámano Ortega

---

## 📁 Archivos incluidos

### Carpeta "graficosSvg"

| Archivo                                           | Descripción                                                    |
|---------------------------------------------------|----------------------------------------------------------------|
| [unCilindro](./graficosSvg/unCilindro.svg)        | Gráfico de Inkscape de la vista con un cilindro neumático.     |
| [dosCilindros](./graficosSvg/dosCilindros.svg)    | Gráfico de Inkscape de la vista con dos cilindros neumáticos.  |
| [tresCilindros](./graficosSvg/tresCilindros.svg)  | Gráfico de Inkscape de la vista con tres cilindros neumáticos. |


### Carpeta "vistasWeb"

| Archivo                                           | Descripción                                                                                         |
|---------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| [unCilindro](./vistasWeb/unCilindro.html)         | Archivo .html servido por la aplicación cuando se selecciona la vista de un cilindro neumático.     |
| [dosCilindros](./vistasWeb/dosCilindros.html)     | Archivo .html servido por la aplicación cuando se selecciona la vista de dos cilindros neumáticos.  |
| [tresCilindros](./vistasWeb/tresCilindros.html)   | Archivo .html servido por la aplicación cuando se selecciona la vista de tres cilindros neumáticos. |


### Carpeta "vistasPrevias"

| Archivo                                    | Descripción                                                                                                                         |
|--------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| [prevUno](./vistasPrevias/prevUno.png)     | Archivo .png que se muestra en la sección de vista previa de la aplicación al seleccionar el sistema con un cilindro neumático.     |
| [prevDos](./vistasPrevias/prevDos.png)     | Archivo .png que se muestra en la sección de vista previa de la aplicación al seleccionar el sistema con dos cilindros neumáticos.  |
| [prevTres](./vistasPrevias/prevTres.png)   | Archivo .png que se muestra en la sección de vista previa de la aplicación al seleccionar el sistema con tres cilindros neumáticos. |

### GUI folder

| Subfolder                | Files                                         | Description                                                                                            |
|--------------------------|-----------------------------------------------|--------------------------------------------------------------------------------------------------------|
| [Installer](./GUI/Installer)                                             | `HILed.msi`, `setup.exe`                  | Windows installer and setup launcher for HIL emulator      |
| [Visual Studio Project](./GUI/Visual%20Studio%20Community%20Project.zip) | `.vs`, `prueba`, `Prueba.sln`             | Visual Studio config/cache, source code, and project files |

### MATLAB Simulations folder

#### Ball & Beam folder

| Subfolder     | Files                                  | Description                                                                                                                           |
|---------------|----------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| [control P](./MATLAB%20simulations/Ball%20%26%20Beam/control%20P)   | `raiz.m`, `bloques_P.slx`, `data.csv` | MATLAB script, Simulink model with P controller, and captured experimental data  |
| [control PD](./MATLAB%20simulations/Ball%20%26%20Beam/control%20PD) | `raiz.m`, `bloques_PD.slx`, `data.csv`| MATLAB script, Simulink model with PD controller, and captured experimental data |

#### Gear Motor and Motor folder

| Subfolder     | Files                                   | Description                                                                                        |
|---------------|-----------------------------------|----------------------------------------------------------------------------------------------------------|
| [Gear Motor](./MATLAB%20simulations/Gear%20Motor) | `raiz.m`, `bloques.slx`, `data.csv`      | MATLAB script, Simulink model, and captured experimental data |
| [Motor](./MATLAB%20simulations/Motor)             | `raiz.m`, `bloques_motor.slx`, `data.csv`| MATLAB script, Simulink model, and captured experimental data |

### PCB folder

| Subfolder         | Script/File Names      | Description                                                                                                                       |
|-------------------|------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| [Altium Designer](./PCB/Altium%20Designer) | `PCB_emuladorHIL_2025-01-22.pcbdoc`, `Sheet_1_2025-01-22.schdoc` | Altium Designer layout and schematic of HIL emulator           |
| [EasyEDA](./PCB/EasyEDA)                   | `PCB_*.json`, `SCH_*.json`                             | PCB layout and schematic in EasyEDA format                               |
| [Gerber](./PCB/GERBER.zip)                 | Various `.DRL`, `.G*` files + `How-to-order-PCB.txt`   | Drill files, Gerber files for PCB layers, and manufacturing instructions |

---

## 💻 Software Requirements

- Visual Studio Code **1.89.0** or later  
- Visual Studio **2022 17.14.7** or later  
- MATLAB **R2021b** or later  
- Windows **10/11 x64**  
- PICO C SDK **1.5.1** or later ([installation guide](https://www.youtube.com/watch?v=gElPEETEqHI))

---

## 📬 Contact

For questions or replication of results:  
📧 [victor.samano@itcelaya.edu.mx](mailto:victor.samano@itcelaya.edu.mx)
