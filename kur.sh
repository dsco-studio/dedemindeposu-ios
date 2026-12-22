#!/bin/bash
# D&S Co. bulut kurulumu: (1) Google Play'e surum yukleyen anahtarsiz robot hesap, (2) 4 oyunun Firebase kaydi.
# Cloud Shell'de Serkan'in kendi oturumuyla calisir. Icinde sifre/anahtar yoktur.
P=dsco-yayin-robotu; DEPO=dsco-studio/dedemindeposu-ios; SA=play-yayin
adim(){ echo; echo "### $*"; }
adim proje
gcloud projects describe $P >/dev/null 2>&1 || gcloud projects create $P --name="DSCo yayin robotu" --quiet
gcloud config set project $P --quiet
adim servisler
gcloud services enable androidpublisher.googleapis.com iamcredentials.googleapis.com sts.googleapis.com iam.googleapis.com firebase.googleapis.com cloudresourcemanager.googleapis.com serviceusage.googleapis.com --project $P --quiet && echo SERVIS_TAMAM
NO=$(gcloud projects describe $P --format='value(projectNumber)')
adim robot
gcloud iam service-accounts create $SA --display-name="Play yayin robotu" --project $P --quiet 2>&1 | tail -1
sleep 8
dene(){ local i; for i in $(seq 1 12); do "$@" >/tmp/dene 2>&1 && return 0; grep -qi "already exists" /tmp/dene && { echo ZATEN_VAR; return 0; }; sleep 10; done; tail -2 /tmp/dene; return 1; }
gcloud config set project $P --quiet 2>/dev/null
dene gcloud iam workload-identity-pools create github --location=global --display-name=GitHub --project $P --quiet && echo HAVUZ_TAMAM
dene gcloud iam workload-identity-pools providers create-oidc depo --location=global --workload-identity-pool=github --issuer-uri=https://token.actions.githubusercontent.com --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" --attribute-condition="assertion.repository=='$DEPO' && assertion.ref=='refs/heads/yayin'" --project $P --quiet && echo SAGLAYICI_TAMAM
dene gcloud iam service-accounts add-iam-policy-binding $SA@$P.iam.gserviceaccount.com --role=roles/iam.workloadIdentityUser --member="principalSet://iam.googleapis.com/projects/$NO/locations/global/workloadIdentityPools/github/attribute.repository/$DEPO" --project $P --quiet && echo BAG_TAMAM
adim firebase
T(){ gcloud auth print-access-token; }
F=https://firebase.googleapis.com/v1beta1
api(){ curl -s -X "$1" -H "Authorization: Bearer $(T)" -H "x-goog-user-project: $P" -H 'Content-Type: application/json' ${3:+-d "$3"} "$F/$2"; }
for i in $(seq 1 30); do api GET projects/cay-ocagi-fceb8 | grep -q '"projectId"' && { echo API_HAZIR; break; }; sleep 10; done
HESAP=$(api GET projects/cay-ocagi-fceb8/analyticsDetails | python3 -c "import sys,json;print(json.load(sys.stdin).get('analyticsProperty',{}).get('analyticsAccountId',''))")
echo "ANALYTICS_HESAP ${HESAP:-YOK}"
while IFS='|' read -r ID AD PK AS <&3; do
  echo "--- $AD"
  gcloud projects describe $ID >/dev/null 2>&1 || gcloud projects create $ID --name="$AD" --quiet 2>&1 | tail -1
  gcloud services enable firebase.googleapis.com --project $ID --quiet
  for i in $(seq 1 8); do api POST "projects/$ID:addFirebase" '{}' >/tmp/fb; grep -q '"error"' /tmp/fb || break; grep -q ALREADY_EXISTS /tmp/fb && break; sleep 8; done; tr -d '\n' </tmp/fb | cut -c1-160; echo
  for i in $(seq 1 20); do api GET "projects/$ID" | grep -q '"state": "ACTIVE"' && break; sleep 3; done
  [ -n "$HESAP" ] && { api POST "projects/$ID:addGoogleAnalytics" "{\"analyticsAccountId\":\"$HESAP\"}" | tr -d '\n' | cut -c1-160; echo; sleep 6; }
  api POST "projects/$ID/iosApps" "{\"displayName\":\"$AD iOS\",\"bundleId\":\"$PK\",\"appStoreId\":\"$AS\"}" | tr -d '\n' | cut -c1-120; echo
  api POST "projects/$ID/androidApps" "{\"displayName\":\"$AD Android\",\"packageName\":\"$PK\"}" | tr -d '\n' | cut -c1-120; echo
  gcloud projects add-iam-policy-binding $ID --member="serviceAccount:$SA@$P.iam.gserviceaccount.com" --role=roles/firebase.viewer --condition=None --quiet >/dev/null && echo OKUMA_TAMAM
done 3<<L
dsco-lokum-ustasi|Lokum Ustasi|com.dsco.lokumustasi|6848848243
dsco-ucte-uc|Ucte Uc|com.dsco.ucteuc|6850544866
dsco-vizir|Vizir|com.dsco.vizir|6850545342
dsco-pati-vapuru|Pati Vapuru|com.dsco.pativapuru|6850791064
L
sleep 10
for ID in dsco-lokum-ustasi dsco-ucte-uc dsco-vizir dsco-pati-vapuru; do echo "$ID ios=$(api GET projects/$ID/iosApps | grep -c '"appId"') android=$(api GET projects/$ID/androidApps | grep -c '"appId"') ga=$(api GET projects/$ID/analyticsDetails | grep -c analyticsAccountId)"; done
echo "PROJE_NO $NO"
echo "ROBOT $SA@$P.iam.gserviceaccount.com"
echo "=== BITTI ==="
