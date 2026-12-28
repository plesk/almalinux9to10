# Copyright 1999 - 2026. WebPros International GmbH. All rights reserved.

import typing
from functools import partial

from pleskdistup import actions as common_actions
from pleskdistup.common import action, files, leapp_configs, util
from .common import get_adapted_repository


class FixupImunify(action.ActiveAction):
    def __init__(self):
        self.name = "fixing up imunify360"

    def _find_imunify_repo_files(self) -> typing.List[str]:
        return files.find_files_case_insensitive("/etc/yum.repos.d", ["imunify*.repo"])

    def _is_required(self) -> bool:
        return len(self._find_imunify_repo_files()) > 0

    def _prepare_action(self) -> action.ActionResult:
        repofiles = self._find_imunify_repo_files()

        leapp_configs.add_repositories_mapping_json(repofiles,
                                               do_adapt_repository=partial(get_adapted_repository, keep_id=False),
                                               mapjson_path=leapp_configs.LEAPP_MAP_JSON_PATH,
                                               distro="almalinux",
                                               source_major_version="9",
                                               target_major_version="10")

        # For some reason leapp replaces the libssh2 package on installation. It's fine in most cases,
        # but imunify packages require libssh2. So we should use PRESENT action to keep it.
        leapp_configs.set_package_action("libssh2", leapp_configs.LeappActionType.PRESENT)
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()


class AdoptKolabRepositories(action.ActiveAction):
    def __init__(self):
        self.name = "adopting kolab repositories"

    def _find_kolab_repo_files(self) -> typing.List[str]:
        return files.find_files_case_insensitive("/etc/yum.repos.d", ["kolab*.repo"])

    def _is_required(self) -> bool:
        return len(self._find_kolab_repo_files()) > 0

    def _prepare_action(self) -> action.ActionResult:
        repofiles = self._find_kolab_repo_files()

        leapp_configs.add_repositories_mapping_json(
            repofiles,
            ignore=[
                "kolab-16-source",
                "kolab-16-testing-source",
                "kolab-16-testing-candidate-source",
            ],
            do_adapt_repository=partial(get_adapted_repository, keep_id=False),
            mapjson_path=leapp_configs.LEAPP_MAP_JSON_PATH,
            distro="almalinux",
            source_major_version="9",
            target_major_version="10",
        )
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        for file in self._find_kolab_repo_files():
            leapp_configs.adopt_repositories(file,
                                            do_adapt_repository=partial(get_adapted_repository, keep_id=False))

        util.logged_check_call(["/usr/bin/dnf", "-y", "update"])
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()

    def estimate_prepare_time(self) -> int:
        return 30

    def estimate_post_time(self) -> int:
        return 2 * 60


class UpdatePleskExtensionsAfterConversion(common_actions.UpdatePleskExtensions):
    """Update the Plesk extensions once the server runs the target OS.

    The common action does its work in the prepare phase, which is what the
    Debian and Ubuntu converters need because they dist-upgrade within the same
    phase. A leapp based conversion happens between the prepare and the finish
    phase, so updating the extensions in the prepare phase would just update
    them for the source OS. Doing it in the finish phase instead gets the
    builds made for the target OS.
    """

    def _prepare_action(self) -> action.ActionResult:
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        return super()._prepare_action()

    def estimate_prepare_time(self) -> int:
        return 0

    def estimate_post_time(self) -> int:
        return super().estimate_prepare_time()
