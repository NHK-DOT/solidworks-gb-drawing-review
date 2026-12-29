"""Read active SOLIDWORKS drawing. No edits, rebuild, opening or saving any CAD document."""

from pathlib import Path
import json
import argparse


def get(obj, name):
    val = getattr(obj, name)
    return val() if callable(val) and not hasattr(val, "_oleobj_") else val


def obj(raw):
    if hasattr(raw, "_oleobj_"):
        return raw
    import win32com.client as wc

    return wc.Dispatch(raw)


def inspect(m):
    if m is None or get(m, "GetType") != 3:
        raise ValueError("Activate a SOLIDWORKS drawing first.")
    result = {"drawing": get(m, "GetPathName"), "sheets": []}
    names = get(m, "GetSheetNames")
    for i, raw in enumerate(get(m, "GetViews")):
        sheet = {"name": names[i], "views": []}
        result["sheets"].append(sheet)
        for index, entry in enumerate(raw):
            v = obj(entry)
            r = {
                "view": get(v, "GetName2"),
                "sheet_container": index == 0,
                "annotations": 0,
                "dangling": [],
                "unknown": [],
                "dimensions": [],
                "types": {},
            }
            sheet["views"].append(r)
            if index:
                r["ref"] = get(v, "GetReferencedModelName")
                ref = v.ReferencedDocument
                r["resolved"] = get(ref, "GetPathName") if ref is not None else ""
                r["scale"] = v.ScaleDecimal
            for a0 in get(v, "GetAnnotations") or ():
                a = obj(a0)
                r["annotations"] += 1
                kind = str(get(a, "GetType"))
                r["types"][kind] = r["types"].get(kind, 0) + 1
                try:
                    if get(a, "IsDangling"):
                        r["dangling"].append([kind, r["annotations"]])
                except Exception as ex:
                    r["unknown"].append(["annotation", kind, str(ex)])
            r["dimension_count"] = get(v, "GetDisplayDimensionCount")
            for d0 in get(v, "GetDisplayDimensions") or ():
                try:
                    d = obj(d0).GetDimension2(0)
                    r["dimensions"].append(
                        {
                            "name": d.FullName,
                            "system_value": d.SystemValue,
                            "tolerance_type": d.Tolerance.Type,
                        }
                    )
                except Exception as ex:
                    r["unknown"].append(["dimension", str(ex)])
    return result


def summary(report):
    """Return counts only. No names, paths, source values or exception strings."""
    views = [v for sheet in report["sheets"] for v in sheet["views"]]
    models = [v for v in views if not v["sheet_container"]]
    return {
        "sheets": len(report["sheets"]),
        "views": len(models),
        "empty_resolved_path": sum(not v["resolved"] for v in models),
        "annotations": sum(v["annotations"] for v in views),
        "display_dimensions": sum(v["dimension_count"] for v in views),
        "dimensions_read": sum(len(v["dimensions"]) for v in views),
        "geometric_tolerances": sum(v["types"].get("5", 0) for v in views),
        "dangling": sum(len(v["dangling"]) for v in views),
        "unknown": sum(len(v["unknown"]) for v in views),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--out",
        type=Path,
        help="Write new local JSON, including absolute project paths.",
    )
    p.add_argument(
        "--summary-only", action="store_true", help="Print counts without project data."
    )
    args = p.parse_args()
    try:
        import win32com.client as wc
    except ImportError:
        p.error("Install pywin32 on Windows for the active drawing check.")
    try:
        report = inspect(wc.GetActiveObject("SldWorks.Application").ActiveDoc)
    except Exception as exc:
        p.error(
            "Cannot inspect the active drawing. Open a drawing in SOLIDWORKS first."
            if args.summary_only
            else str(exc)
        )
    if args.summary_only:
        report = summary(report)
    data = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.out.exists():
            p.error("Output file already exists. Use a new name.")
        with args.out.open("x", encoding="utf-8") as f:
            f.write(data)
    else:
        print(data)


if __name__ == "__main__":
    main()
