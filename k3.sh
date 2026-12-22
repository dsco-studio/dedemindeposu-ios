#!/bin/bash
# Eksik kalanlar: Pati Firebase projesi ve Vizir Android uygulamasi
P=dsco-yayin-robotu; SA=play-yayin; F=https://firebase.googleapis.com/v1beta1; HESAP=421649591
api(){ curl -s -X "$1" -H "Authorization: Bearer $(gcloud auth print-access-token)" -H "x-goog-user-project: $P" -H 'Content-Type: application/json' ${3:+-d "$3"} "$F/$2"; }
gcloud config set project $P --quiet 2>/dev/null
echo "Vizir android:"; api POST "projects/dsco-vizir/androidApps" '{"displayName":"Vizir Android","packageName":"com.dsco.vizir"}' | tr -d '\n' | cut -c1-160; echo
gcloud projects list --format='value(projectId)' | tr '\n' ' '; echo
ID=dsco-pati-vapuru
gcloud projects create $ID --name="Pati Vapuru" --quiet 2>&1 | head -5
gcloud projects describe $ID --format='value(projectId,lifecycleState)' 2>&1 | head -3
