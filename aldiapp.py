import tkinter as tk
from tkinter import ttk
from tkinter import filedialog

ROW_HEIGHT = 30  # pixels per row

class VirtualProductList(tk.Frame):
    def __init__(self, master, products, on_add):
        super().__init__(master)
        self.products = products
        self.on_add = on_add
        self.start_index = 0
        self.visible_rows = []

        # Canvas + Scrollbar
        self.canvas = tk.Canvas(self, height=400)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)  # Windows/macOS
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self._on_scroll)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Frame inside canvas
        self.inner = tk.Frame(self.canvas)
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        # Bind scrolling
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self._init_rows()
        self._update_rows()

    def _init_rows(self):
        visible_count = self.canvas.winfo_height() // ROW_HEIGHT or 15
        for i in range(visible_count):
            brand_lbl = tk.Label(self.inner, anchor="w")
            name_lbl = tk.Label(self.inner, anchor="w")
            price_lbl = tk.Label(self.inner, anchor="center")
            add_btn = tk.Button(self.inner, text="Add", bg="lightgreen",
                                activebackground="green")

            brand_lbl.grid(row=i, column=0, sticky="ew", padx=2, pady=1)
            name_lbl.grid(row=i, column=1, sticky="ew", padx=2, pady=1)
            price_lbl.grid(row=i, column=2, sticky="ew", padx=2, pady=1)
            add_btn.grid(row=i, column=3, sticky="ew", padx=2, pady=1)

            self.visible_rows.append((brand_lbl, name_lbl, price_lbl, add_btn))

        # Set proportional scaling like Treeview
        self.inner.grid_columnconfigure(0, weight=2)  # Brand ~20%
        self.inner.grid_columnconfigure(1, weight=5)  # Name ~55%
        self.inner.grid_columnconfigure(2, weight=2)  # Price ~15%
        self.inner.grid_columnconfigure(3, weight=1)  # Add ~10%

        self.canvas.configure(scrollregion=(0, 0, 0, len(self.products) * ROW_HEIGHT))

    def _update_rows(self):
        for i, widgets in enumerate(self.visible_rows):
            idx = self.start_index + i
            if idx < len(self.products):
                item = self.products[idx]
                brand_lbl, name_lbl, price_lbl, add_btn = widgets
                brand_lbl.config(text=item['brand'])
                name_lbl.config(text=item['name'])
                price_lbl.config(text=item['price'])
                add_btn.config(command=lambda it=item: self.on_add(it))
                for w in widgets:
                    w.grid()
            else:
                for w in widgets:
                    w.grid_remove()

    def _on_resize(self, event):
        self.canvas.itemconfig(self.window, width=event.width)
        needed = event.height // ROW_HEIGHT
        current = len(self.visible_rows)

        if needed > current:
            for i in range(current, needed):
                brand_lbl = tk.Label(self.inner, anchor="w")
                name_lbl = tk.Label(self.inner, anchor="w")
                price_lbl = tk.Label(self.inner, anchor="center")
                add_btn = tk.Button(self.inner, text="Add", bg="lightgreen",
                                    activebackground="green")

                brand_lbl.grid(row=i, column=0, sticky="ew", padx=2, pady=1)
                name_lbl.grid(row=i, column=1, sticky="ew", padx=2, pady=1)
                price_lbl.grid(row=i, column=2, sticky="ew", padx=2, pady=1)
                add_btn.grid(row=i, column=3, sticky="ew", padx=2, pady=1)

                self.visible_rows.append((brand_lbl, name_lbl, price_lbl, add_btn))

        # Ensure columns scale
        self.inner.grid_columnconfigure(0, weight=2)
        self.inner.grid_columnconfigure(1, weight=5)
        self.inner.grid_columnconfigure(2, weight=2)
        self.inner.grid_columnconfigure(3, weight=1)

        self._update_rows()

    def _on_mousewheel(self, event):
        # Windows/macOS: event.delta is ±120 per notch
        steps = int(-event.delta / 120)
        max_start = max(0, len(self.products) - len(self.visible_rows))
        self.start_index = max(0, min(self.start_index + steps, max_start))
        self._update_rows()
        # keep scrollbar thumb in sync


    def _on_scroll(self, *args):
        self.canvas.yview(*args)
        fraction = float(args[1]) if args[0] == "moveto" else self.canvas.yview()[0]
        max_start = max(0, len(self.products) - len(self.visible_rows))
        self.start_index = int(fraction * max_start)
        self._update_rows()



    def update_products(self, products):
        self.products = products
        self.start_index = 0
        self.canvas.configure(scrollregion=(0, 0, 0, len(self.products) * ROW_HEIGHT))
        self._update_rows()



class AldiApp:
    def __init__(self, root, items):
        self.root = root
        self.root.title("Aldi Product Browser")

        self.all_items = items
        self.filtered_items = items.copy()
        self.selected_items = []
        self._next_id = 1  # unique id for selected items

        # --- Search bar ---
        search_frame = tk.Frame(root)
        search_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(search_frame, text="Search:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=5)
        search_entry.bind("<KeyRelease>", self.update_filter)

        # --- Product list (Virtualized) ---
        tk.Label(root, text="Products:").pack(anchor="w", padx=5)

        prod_frame = tk.Frame(root)
        prod_frame.pack(fill="both", expand=True)

        # Use VirtualProductList instead of Treeview
        self.product_list = VirtualProductList(prod_frame, self.filtered_items, self.add_item)
        self.product_list.pack(fill="both", expand=True)

        # --- Selected items list (scrollable with Remove buttons) ---
        tk.Label(root, text="Selected Items:").pack(anchor="w", padx=5)

        sel_container = tk.Frame(root)
        sel_container.pack(fill="both", expand=True)

        self.sel_canvas = tk.Canvas(sel_container)
        sel_scrollbar = ttk.Scrollbar(sel_container, orient="vertical", command=self.sel_canvas.yview)
        self.selected_frame = tk.Frame(self.sel_canvas)

        self.sel_frame_window = self.sel_canvas.create_window((0, 0), window=self.selected_frame, anchor="nw")
        self.sel_canvas.bind("<Configure>", self._resize_sel_frame)

        self.selected_frame.bind(
            "<Configure>",
            lambda e: self.sel_canvas.configure(scrollregion=self.sel_canvas.bbox("all"))
        )

        self.sel_canvas.configure(yscrollcommand=sel_scrollbar.set)
        self.sel_canvas.pack(side="left", fill="both", expand=True)
        sel_scrollbar.pack(side="right", fill="y")


        # --- Total + Save button ---
        bottom_frame = tk.Frame(root)
        bottom_frame.pack(fill="x", padx=5, pady=5)

        self.total_var = tk.StringVar(value="Total: €0.00")
        tk.Label(bottom_frame, textvariable=self.total_var, font=("Arial", 12, "bold")).pack(side="left")

        save_btn = tk.Button(bottom_frame, text="Save to File", bg="lightblue", command=self.save_to_file)
        save_btn.pack(side="right")

    # --- Selected items handling ---
    def _resize_sel_frame(self, event):
        self.sel_canvas.itemconfig(self.sel_frame_window, width=event.width)

    def update_filter(self, event=None):
        query = self.search_var.get().strip().lower()

        if not query:
            # No search text → show all items
            self.filtered_items = self.all_items.copy()
        else:
            # Split query into words so "crane pants" matches brand+name together
            tokens = query.split()
            self.filtered_items = [
                item for item in self.all_items
                if all(
                    t in (item['brand'] + " " + item['name']).lower()
                    for t in tokens
                )
            ]

        # Push the filtered list into the product list
        self.product_list.update_products(self.filtered_items)


    def add_item(self, item):
        # Make a copy and assign a unique id
        entry = {
            '_id': self._next_id,
            'brand': item['brand'],
            'name': item['name'],
            'price': item['price']
        }
        self._next_id += 1

        self.selected_items.append(entry)
        self._refresh_selected()

    def remove_item_by_id(self, item_id):
        self.selected_items = [i for i in self.selected_items if i['_id'] != item_id]
        self._refresh_selected()

    def _refresh_selected(self):
        for widget in self.selected_frame.winfo_children():
            widget.destroy()

        for row_index, item in enumerate(self.selected_items):
            tk.Label(self.selected_frame, text=item['brand'], anchor="w").grid(row=row_index, column=0, sticky="ew", padx=2, pady=2)
            tk.Label(self.selected_frame, text=item['name'], anchor="w").grid(row=row_index, column=1, sticky="ew", padx=2, pady=2)
            tk.Label(self.selected_frame, text=item['price'], anchor="center").grid(row=row_index, column=2, sticky="ew", padx=2, pady=2)

            remove_btn = tk.Button(
                self.selected_frame, text="Remove", bg="red", fg="white", activebackground="darkred", command=lambda _id=item['_id']: self.remove_item_by_id(_id)
            )
            remove_btn.grid(row=row_index, column=3, sticky="ew", padx=2, pady=2)

        self.selected_frame.grid_columnconfigure(0, weight=1)
        self.selected_frame.grid_columnconfigure(1, weight=3)
        self.selected_frame.grid_columnconfigure(2, weight=1)
        self.selected_frame.grid_columnconfigure(3, weight=0)

        self.update_total()

    def update_total(self):
        total = 0.0
        for item in self.selected_items:
            try:
                total += float(item['price'].replace("€", "").strip())
            except ValueError:
                pass
        self.total_var.set(f"Total: €{total:.2f}")

    def save_to_file(self):
        if not self.selected_items:
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            title="Save Selected Items"
        )
        if not file_path:
            return
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("Selected Items:\n")
            for item in self.selected_items:
                f.write(f"{item['brand']} - {item['name']} - {item['price']}\n")
            f.write("\n")
            f.write(self.total_var.get())

    # --- Mousewheel scrolling for selected list ---
    def _on_mousewheel(self, event):
        self.sel_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def _on_mousewheel_linux(self, event):
        if event.num == 4:
            self.sel_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.sel_canvas.yview_scroll(1, "units")
