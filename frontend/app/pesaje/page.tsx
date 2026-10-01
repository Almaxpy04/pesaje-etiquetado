"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { waitForDebugger } from "inspector";

export default function PesajePage() {
  const router = useRouter();

  const [checkingSession, setCheckingSession] = useState(true);

  const [excelInfo, setExcelInfo] = useState<{
  original_name: string;
  uploaded_at: string;
  } | null>(null);
  const [uploadingExcel, setUploadingExcel] = useState(false);
  const [excelError, setExcelError] = useState("");
  const [cliente, setCliente] = useState("");
  const [clientes, setClientes] = useState<string[]>([]);
  const [productos, setProductos] = useState<string[]>([]);
  const [ops, setOps] = useState<string[]>([]);
  const [opNro, setOpNro] = useState("");
  const [codigo, setCodigo] = useState("");
  const [producto, setProducto] = useState("");
  const [maquina, setMaquina] = useState("");
  const [turno, setTurno] = useState("A");
  const [operario, setOperario] = useState("");
  const [nroPaquete, setNroPaquete] = useState("");
  const [peso, setPeso] = useState("--.--");
  const [stationConnected, setStationConnected] = useState(false);
  const [printMessage, setPrintMessage] = useState("");
  const [printing, setPrinting] = useState(false);
  const [cantidad, setCantidad] = useState("");
  const [lote, setLote] = useState("");
  const [readingWeight, setReadingWeight] = useState(false);
  const [weightError, setWeightError] = useState("");

  async function loadCurrentExcel() {
    const response = await fetch(
      "http://localhost:8000/excel/current",
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      return;
    }

    const data = await response.json();

    if (data.active) {
      setExcelInfo(data.file);
    } else {
      setExcelInfo(null);
    }
  }

  async function loadStationStatus() {
    const response = await fetch(
      "http://localhost:8000/agent/stations/film-5",
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setStationConnected(false);
      setPeso("--.--");
      return;
    }

    const data = await response.json();

    setStationConnected(data.connected);

    if (!data.connected) {
      setPeso("--.--");
    }
  }

  useEffect(() => {
    loadStationStatus();

    const interval = setInterval(() => {
      loadStationStatus();
    }, 10000);

    return () => clearInterval(interval);
  }, []);

  async function loadClients() {
    const response = await fetch(
      "http://localhost:8000/excel/clients",
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setClientes([]);
      return;
    }

    const data = await response.json();

    setClientes(data.clients);
  }

  async function loadProducts(clienteSeleccionado: string) {
    if (!clienteSeleccionado) {
      setProductos([]);
      setProducto("");
      return;
    }

    const response = await fetch(
      `http://localhost:8000/excel/products?cliente=${encodeURIComponent(
        clienteSeleccionado
      )}`,
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setProductos([]);
      setProducto("");
      return;
    }

    const data = await response.json();

    setProductos(data.products);
    setProducto("");
  }

  async function loadOps(
    clienteSeleccionado: string,
    productoSeleccionado: string
  ) {
    if (!clienteSeleccionado || !productoSeleccionado) {
      setOps([]);
      setOpNro("");
      return;
    }

    const response = await fetch(
      `http://localhost:8000/excel/ops?cliente=${encodeURIComponent(
        clienteSeleccionado
      )}&producto=${encodeURIComponent(productoSeleccionado)}`,
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setOps([]);
      setOpNro("");
      return;
    }

    const data = await response.json();

    setOps(data.ops);
    setOpNro("");
  }

  async function loadRowDetails(
    clienteSeleccionado: string,
    productoSeleccionado: string,
    opSeleccionada: string
  ) {
    if (
      !clienteSeleccionado ||
      !productoSeleccionado ||
      !opSeleccionada
    ) {
      setCantidad("");
      setMaquina("");
      setCodigo("");
      setLote("");
      setNroPaquete("");
      return;
    }

    const response = await fetch(
      `http://localhost:8000/excel/row?cliente=${encodeURIComponent(
        clienteSeleccionado
      )}&producto=${encodeURIComponent(
        productoSeleccionado
      )}&op_nro=${encodeURIComponent(opSeleccionada)}`,
      {
        credentials: "include",
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setCantidad("");
      setMaquina("");
      setCodigo("");
      setLote("");
      setNroPaquete("");
      return;
    }

    const result = await response.json();
    const data = result.data;

    setCantidad(data.cantidad);
    setMaquina(data.maquina);
    setCodigo(data.codigo);
    setLote(data.lote);
    setNroPaquete(data.nro_paquete_bobina);
  }

  useEffect(() => {
    async function checkSession() {
      const response = await fetch(
        "http://localhost:8000/auth/me",
        {
          credentials: "include",
        }
      );

      if (!response.ok) {
        router.replace("/");
        return;
      }

      await loadCurrentExcel();
      await loadClients();

      setCheckingSession(false);
    }

    checkSession();

  }, [router]);

  if (checkingSession) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-100">
        <p className="text-slate-500">Verificando sesión...</p>
      </main>
    );
  }

  async function handleExcelChange(
  event: React.ChangeEvent<HTMLInputElement>
  ) {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setUploadingExcel(true);
    setExcelError("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(
        "http://localhost:8000/excel/upload",
        {
          method: "POST",
          credentials: "include",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        setExcelError(data.detail || "No se pudo cargar el Excel");
        return;
      }

      await loadCurrentExcel();
      await loadClients();
    } catch {
      setExcelError("No se pudo conectar con el servidor");
    } finally {
      setUploadingExcel(false);

      // Permite seleccionar nuevamente el mismo archivo.
      event.target.value = "";
    }
  }

  async function handleReadWeight() {
    setReadingWeight(true);
    setWeightError("");
    setPeso("--.--");

    try {
      const requestResponse = await fetch(
        "http://localhost:8000/agent/stations/film-5/weight-request",
        {
          method: "POST",
          credentials: "include",
        }
      );

      if (!requestResponse.ok) {
        setWeightError("No se pudo solicitar el peso.");
        return;
      }

      const maxAttempts = 30;

      for (let attempt = 0; attempt < maxAttempts; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 1000));

        const statusResponse = await fetch(
          "http://localhost:8000/agent/stations/film-5/weight-request",
          {
            credentials: "include",
            cache: "no-store",
          }
        );

        if (!statusResponse.ok) {
          continue;
        }

        const data = await statusResponse.json();

        if (data.status === "completed") {
          setPeso(Number(data.weight_kg).toFixed(2));
          return;
        }
      }

      setWeightError(
        "No se recibió el peso de la balanza a tiempo."
      );
    } catch {
      setWeightError(
        "No se pudo conectar con el servidor."
      );
    } finally {
      setReadingWeight(false);
    }
  }

  async function handlePrint() {
    const labelData = {
      cliente,
      op_nro: opNro,
      codigo,
      producto,
      maquina,
      turno,
      operario,
      nro_paquete_bobina: nroPaquete,
      peso_kg: peso,
    };

    setPrinting(true);
    setPrintMessage("");

    try {
      const response = await fetch("http://localhost:8000/print", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        credentials: "include",
        body: JSON.stringify(labelData),
      });

      const data = await response.json();

      if (!response.ok) {
        setPrintMessage("No se pudo procesar la etiqueta.");
        return;
      }

      setPrintMessage(data.message);
    } catch {
      setPrintMessage("No se pudo conectar con el servidor.");
    } finally {
      setInterval(() => {
        setPrinting(false);
        setPrintMessage("");
      }, 2000); // Espera 2 segundos antes de permitir otra impresión
    }
  }

  async function handleLogout() {
  await fetch("http://localhost:8000/auth/logout", {
    method: "POST",
    credentials: "include",
  });

  router.replace("/");
}

return (
  <main className="min-h-screen bg-slate-100">
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-8 py-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">
          Sistema de Pesaje
        </h1>

        <p className="text-sm text-slate-500">
          Estación: FILM 5
        </p>
      </div>

      <button
        onClick={handleLogout}
        className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
      >
        Salir
      </button>
    </header>

    <main className="mx-auto max-w-6xl p-8">
      <section className="rounded-2xl bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium text-slate-500">
            Archivo activo
          </p>

          <label className="cursor-pointer rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100">
            {uploadingExcel ? "Cargando..." : "Cambiar Excel"}

            <input
              type="file"
              accept=".xlsx"
              onChange={handleExcelChange}
              disabled={uploadingExcel}
              className="hidden"
            />
          </label>
        </div>

        {excelInfo ? (
          <div className="mt-3">
            <p className="text-lg font-semibold text-slate-900">
              📄 {excelInfo.original_name}
            </p>

            <p className="mt-1 text-sm text-slate-500">
              Actualizado:{" "}
              {new Date(excelInfo.uploaded_at).toLocaleString("es-PY")}
            </p>
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-500">
            No hay ningún Excel cargado.
          </p>
        )}

        {excelError && (
          <p className="mt-4 text-sm text-red-600">
            {excelError}
          </p>
        )}
      </section>

      <section className="mt-6 rounded-2xl bg-white p-6 shadow-sm">
        <div className="mb-6">
          <h2 className="text-xl font-semibold text-slate-900">
            Datos de producción
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Complete los datos para generar la etiqueta.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Cliente
            </label>

            <select
              value={cliente}
              onChange={(event) => {
                const selectedClient = event.target.value;

                setCliente(selectedClient);

                setProducto("");
                setProductos([]);

                setOpNro("");
                setOps([]);

                setCantidad("");
                setMaquina("");
                setCodigo("");
                setLote("");
                setNroPaquete("");

                loadProducts(selectedClient);
              }}
              className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 outline-none focus:border-slate-500"
            >
              <option value="">
                Seleccione un cliente
              </option>

              {clientes.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>           

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              OP Nro
            </label>

            <select
              value={opNro}
              onChange={(event) => {
                const selectedOp = event.target.value;

                setOpNro(selectedOp);

                loadRowDetails(
                  cliente,
                  producto,
                  selectedOp
                );
              }}
              disabled={!producto}
              className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 outline-none focus:border-slate-500 disabled:cursor-not-allowed disabled:bg-slate-100"
            >
              <option value="">
                {producto
                  ? "Seleccione una OP"
                  : "Primero seleccione un producto"}
              </option>

              {ops.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Fecha
            </label>

            <input
              type="date"
              defaultValue={new Date().toISOString().split("T")[0]}
              className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-slate-500"
            />
          </div>

          <div className="md:col-span-2">
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Código
            </label>

            <input
              type="text"
              value={codigo}
              readOnly
              className="w-full rounded-lg border border-slate-300 bg-slate-100 px-4 py-3 text-slate-700 outline-none"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Producto
            </label>

            <select
              value={producto}
              onChange={(event) => {
                const selectedProduct = event.target.value;

                setProducto(selectedProduct);

                setOpNro("");
                setOps([]);

                setCantidad("");
                setMaquina("");
                setCodigo("");
                setLote("");
                setNroPaquete("");

                loadOps(cliente, selectedProduct);
              }}
                            disabled={!cliente}
              className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 outline-none focus:border-slate-500 disabled:cursor-not-allowed disabled:bg-slate-100"
            >
              <option value="">
                {cliente
                  ? "Seleccione un producto"
                  : "Primero seleccione un cliente"}
              </option>

              {productos.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Máquina
            </label>

            <input
              type="text"
              value={maquina}
              readOnly
              className="w-full rounded-lg border border-slate-300 bg-slate-100 px-4 py-3 text-slate-700 outline-none"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Cantidad
            </label>

            <input
              type="text"
              value={cantidad}
              readOnly
              className="w-full rounded-lg border border-slate-300 bg-slate-100 px-4 py-3 text-slate-700 outline-none"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Lote
            </label>

            <input
              type="text"
              value={lote}
              readOnly
              className="w-full rounded-lg border border-slate-300 bg-slate-100 px-4 py-3 text-slate-700 outline-none"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Turno
            </label>

            <select
              value={turno}
              onChange={(event) => setTurno(event.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 outline-none focus:border-slate-500"
            >
              <option value="A">A</option>
              <option value="B">B</option>
              <option value="C">C</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Operario
            </label>

            <input
              type="text"
              value={operario}
              onChange={(event) => setOperario(event.target.value)}
              placeholder="Nombre del operario"
              className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-slate-500"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Nro. Paq/Bob
            </label>

            <input
              type="text"
              value={nroPaquete}
              onChange={(event) => setNroPaquete(event.target.value)}
              readOnly
              className="w-full rounded-lg border border-slate-300 bg-slate-100 px-4 py-3 text-slate-700 outline-none"
            />
          </div>

        </div>
      </section>

      <section className="mt-6 rounded-2xl bg-white p-6 shadow-sm">
        <div className="text-center">
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">
            Peso actual
          </p>

          <div className="mt-4 text-5xl font-bold text-slate-900">
            {peso} kg
          </div>

          <p className="mt-3 text-sm text-slate-500">
            Estado de balanza:{" "}
            {stationConnected ? "Conectada" : "Desconectada"}
          </p>

          <button
            type="button"
            onClick={handleReadWeight}
            disabled={!stationConnected || readingWeight}
            className="mt-6 rounded-lg border border-slate-300 px-5 py-3 font-medium text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {readingWeight ? "Leyendo peso..." : "Leer peso"}
          </button>

          {weightError && (
            <p className="mt-3 text-sm text-red-600">
              {weightError}
            </p>
          )}

          <button
            type="button"
            onClick={handlePrint}
            disabled={printing}
            className="mt-8 rounded-xl bg-slate-900 px-8 py-4 text-lg font-semibold text-white transition hover:bg-slate-700"
          >
            {printing ? "Procesando..." : "Imprimir etiqueta"}
          </button>

          {printMessage && (
            <p className="mt-4 text-sm text-slate-600">
              {printMessage}
            </p>
          )}
        </div>
      </section>
</main>
  </main>
);
}