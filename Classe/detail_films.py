import customtkinter as ctk

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


def ouvrir_nouvelle_fenetre():
  # Évite d'ouvrir plusieurs fois la même fenêtre si elle existe déjà
  if (
      hasattr(ouvrir_nouvelle_fenetre, "fenetre")
      and ouvrir_nouvelle_fenetre.fenetre.winfo_exists()
  ):
    ouvrir_nouvelle_fenetre.fenetre.focus()
    return

  nouvelle_fenetre = ctk.CTkToplevel(app)
  nouvelle_fenetre.title("Fenêtre secondaire")
  nouvelle_fenetre.geometry("300x150")
  nouvelle_fenetre.grab_set()  # Optionnel : bloque l'interaction avec la fenêtre principale

  label = ctk.CTkLabel(
      nouvelle_fenetre, text="Voici la deuxième fenêtre", font=("Arial", 15)
  )
  label.pack(pady=20)

  btn_fermer = ctk.CTkButton(
      nouvelle_fenetre, text="Fermer", command=nouvelle_fenetre.destroy
  )
  btn_fermer.pack(pady=10)

  ouvrir_nouvelle_fenetre.fenetre = nouvelle_fenetre


app = ctk.CTk()
app.title("Fenêtre principale")
app.geometry("198x144")

bouton_ouvrir = ctk.CTkButton(
    app, text="Ouvrir une fenêtre", command=ouvrir_nouvelle_fenetre
)
bouton_ouvrir.pack(pady=60)

app.mainloop()


