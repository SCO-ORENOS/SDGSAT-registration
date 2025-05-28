# SDGSAT-registration
Implémentation de la méthode [AROSICS](https://github.com/GFZ/arosics/tree/main) pour améliorer la géométrie des images SDGSAT-1.

## Utilisation
```
git clone https://github.com/SCO-ORENOS/SDGSAT-registration
cd SDGSAT-registration

# Modifier environment.yml si besoin de changer le nom de l'env
conda env create -f environment.yml
conda activate registration

# Modifier config.yml avant de lancer le script
python register.py -c config.yml
```

## Étapes
```mermaid
flowchart LR
    A[Register] --> B
    B[Mask snow*] --> C
    C[Panshapening]
```
### Recalage géométrique
Recalage des produits SDGSAT (PAN et RGB) listées dans la clé `target_products` du fichier config sur l'image PAN de référence spécifiée dans la clé `ref_product` à partir de la méthode AROSICS. Si nécessaire, des produits complémentaires comme les masques neiges sont également recalés.

### Masquage de la neige*
Si spécifié dans la commande de lancement (`--masque snow` ou `-ms`), masquage des pixels enneigés (selon les masques neige fournis recalés) en valeur `NODATA` dans les produits SDGSAT recalés.

### Pansharpening
Création du produit SDGSAT PXS (image RGB à 10 m de résolution) à partir des produits recalés PAN et RGB.
