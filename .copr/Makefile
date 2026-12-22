.PHONY: srpm

srpm:
	dnf -y install rpmdevtools spectool
	mkdir -p $(outdir)
	cp -n $(dir $(spec))*.patch $(outdir)/ 2>/dev/null || true
	spectool -g -C $(outdir) $(spec)
	rpmbuild -bs $(spec) \
		--define "_sourcedir $(outdir)" \
		--define "_srcrpmdir $(outdir)"
